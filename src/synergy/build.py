"""Build the stint, game and team-game tables for every cached game.

    python -m synergy.build [--games N] [--seasons 2021-22 ...] [--workers 8]

Outputs (processed_dir):
    stints.parquet / stints.csv     one row per stint (zero-possession stints kept, flagged)
    games.parquet                   one row per game with the validation checks
    team_games.parquet              play-by-play counts vs. game-log box score per team-game
    build_notes.txt                 every lineup decision that departed from GameRotation
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from multiprocessing import Pool

import pandas as pd

from .clock import period_len
from .io import (game_log, list_game_ids, load_box, load_config, load_pbp, load_rotation,
                 player_index, season_of_game)
from .stints import build_game

_CFG = None
_ROSTERS = None


def _init(cfg_path, rosters):
    global _CFG, _ROSTERS
    _CFG = load_config(cfg_path)
    _ROSTERS = rosters


def season_rosters(cfg: dict, ids: list[str]) -> dict[str, dict[int, dict[int, tuple[str, str]]]]:
    """season -> team_id -> {person_id: (first, last)} from every GameRotation file."""
    out: dict = {}
    for g in ids:
        season = season_of_game(g, cfg)
        rot = load_rotation(cfg["raw_dir"], g)
        for r in rot["rows"]:
            out.setdefault(season, {}).setdefault(r["TEAM_ID"], {}).setdefault(r["PERSON_ID"], (r["PLAYER_FIRST"], r["PLAYER_LAST"]))
    return out


def process_game(game_id: str) -> dict:
    cfg = _CFG
    raw = cfg["raw_dir"]
    season = season_of_game(game_id, cfg)
    actions = load_pbp(raw, game_id)
    rotation = load_rotation(raw, game_id)
    box = load_box(raw, game_id)
    try:
        res = build_game(game_id, actions, rotation, box, player_index(raw), int(season[:4]), _ROSTERS.get(season, {}),
                         deadball_reb_keeps_trip=cfg["stints"].get("deadball_rebound_keeps_trip", True))
    except Exception as e:  # noqa: BLE001
        return {"game_id": game_id, "season": season, "crash": f"{type(e).__name__}: {e}"}
    neutral = game_id in set(cfg["neutral_site_games"])
    gt = cfg["stints"]["garbage_time"]
    rows = []
    for s in res.stints:
        n_s = (s.poss_home + s.poss_away) / 2
        rows.append(dict(
            game_id=game_id, season=season, stint_idx=s.idx, period_start=s.period_start, period_end=s.period_end,
            t_start=s.t_start, t_end=s.t_end, seconds=(s.t_end - s.t_start) / 10,
            home_team=res.home_team, away_team=res.away_team,
            home_players=",".join(map(str, s.home)), away_players=",".join(map(str, s.away)),
            n_home_players=len(s.home), n_away_players=len(s.away),
            pts_home=s.pts_home, pts_away=s.pts_away, poss_home=s.poss_home, poss_away=s.poss_away,
            n_s=n_s, y_s=(100.0 * (s.pts_home - s.pts_away) / n_s) if n_s > 0 else float("nan"),
            home_s=0 if neutral else 1, n_events=s.n_events, period_end_poss=s.period_end_poss,
            garbage_time=int(s.period_start == gt["period"] and s.clock_start <= gt["clock_seconds_remaining"] * 10
                             and abs(s.margin_start) >= gt["margin"]),
            **{f"home_{k.lower()}": v for k, v in s.home_box.items()},
            **{f"away_{k.lower()}": v for k, v in s.away_box.items()},
        ))
    # team-game rows: play-by-play counts next to the league game log (box score for Cup finals)
    tg = []
    log = game_log(raw, season) if game_id.startswith("002") else {}
    for side, team in (("home", res.home_team), ("away", res.away_team)):
        st = res.team_stats[team]
        row = dict(game_id=game_id, season=season, team_id=team, side=side, **{f"pbp_{k}": v for k, v in st.items()})
        lg = log.get((game_id, team))
        if lg is not None:
            row.update(box_FGA=lg["FGA"], box_OREB=lg["OREB"], box_TOV=lg["TOV"], box_FTA=lg["FTA"], box_PTS=lg["PTS"],
                       box_FGM=lg["FGM"], box_FG3A=lg["FG3A"], box_DREB=lg["DREB"], box_MIN=lg["MIN"])
        elif box is not None:
            bs = box[f"{side}Team"]["statistics"]
            row.update(box_FGA=bs["fieldGoalsAttempted"], box_OREB=bs["reboundsOffensive"], box_TOV=bs["turnovers"],
                       box_FTA=bs["freeThrowsAttempted"], box_PTS=bs["points"], box_FGM=bs["fieldGoalsMade"],
                       box_FG3A=bs["threePointersAttempted"], box_DREB=bs["reboundsDefensive"], box_MIN=None)
        tg.append(row)
    game = dict(
        game_id=game_id, season=season, home_team=res.home_team, away_team=res.away_team, neutral=int(neutral),
        periods=max(a["period"] for a in actions), n_stints=len(rows),
        pts_home=res.final["home"], pts_away=res.final["away"],
        rotation_ok_home=int(res.rotation_ok[res.home_team]), rotation_ok_away=int(res.rotation_ok[res.away_team]),
        n_lineup_errors=len(res.lineup_errors), n_notes=len(res.notes),
        five_ok=int(all(r["n_home_players"] == 5 and r["n_away_players"] == 5 for r in rows)),
    )
    return {"game_id": game_id, "season": season, "stints": rows, "team_games": tg, "game": game,
            "notes": res.notes, "errors": res.lineup_errors}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--config", default=None)
    ap.add_argument("--games", type=int, default=None, help="only the first N game ids (debug)")
    ap.add_argument("--seasons", nargs="*", default=None)
    ap.add_argument("--ids", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2) - 1))
    a = ap.parse_args(argv)
    cfg = load_config(a.config)
    ids = list_game_ids(cfg["raw_dir"])
    if a.seasons:
        ids = [g for g in ids if season_of_game(g, cfg) in set(a.seasons)]
    if a.ids:
        ids = [g for g in ids if g in set(a.ids)]
    if a.games:
        ids = ids[: a.games]
    t0 = time.time()
    cfg_path = a.config or os.path.join(cfg["_root"], "config.yaml")
    rosters = season_rosters(cfg, list_game_ids(cfg["raw_dir"]))
    if a.workers > 1:
        with Pool(a.workers, initializer=_init, initargs=(cfg_path, rosters)) as pool:
            results = pool.map(process_game, ids, chunksize=16)
    else:
        _init(cfg_path, rosters)
        results = [process_game(g) for g in ids]
    print(f"built {len(ids)} games in {time.time() - t0:.0f}s")
    crashes = [r for r in results if "crash" in r]
    for r in crashes[:20]:
        print("CRASH", r["game_id"], r["crash"])
    ok = [r for r in results if "crash" not in r]
    stints = pd.DataFrame([row for r in ok for row in r["stints"]])
    games = pd.DataFrame([r["game"] for r in ok])
    tg = pd.DataFrame([row for r in ok for row in r["team_games"]])
    out = cfg["processed_dir"]
    os.makedirs(out, exist_ok=True)
    stints.to_parquet(os.path.join(out, "stints.parquet"), index=False)
    stints.to_csv(os.path.join(out, "stints.csv"), index=False)
    games.to_parquet(os.path.join(out, "games.parquet"), index=False)
    tg.to_parquet(os.path.join(out, "team_games.parquet"), index=False)
    with open(os.path.join(out, "build_notes.txt"), "w", encoding="utf-8") as f:
        for r in ok:
            for e in r["errors"]:
                f.write(f"{r['game_id']}\tERROR\t{e}\n")
            for n in r["notes"]:
                f.write(f"{r['game_id']}\tNOTE\t{n}\n")
    print(f"stints {len(stints)}  games {len(games)}  crashes {len(crashes)}  -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
