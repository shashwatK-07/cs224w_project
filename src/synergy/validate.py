"""Validation checks on the built tables; writes reports/validation_summary.md.

    python -m synergy.validate
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

from .io import load_config, read_json, result_set


def possession_estimate(tg: pd.DataFrame, ft_coef: float) -> pd.Series:
    """Box-score estimate. Box-score OREB counts player rebounds only, so live team offensive
    rebounds (after a missed field goal or a missed final free throw, counted from play-by-play)
    are subtracted as well. Dead-ball team rebounds after a missed non-final free throw are not."""
    return tg.box_FGA - (tg.box_OREB + tg.pbp_TEAM_OREB) + tg.box_TOV + ft_coef * tg.box_FTA


def player_possessions(stints: pd.DataFrame) -> pd.DataFrame:
    """Possessions (average of both teams) and team possessions for every player-season."""
    rows = []
    for side in ("home", "away"):
        d = stints[[f"{side}_players", "season", "n_s", "poss_home", "poss_away", "seconds"]].copy()
        d["pid"] = d[f"{side}_players"].str.split(",")
        d = d.explode("pid")
        d["pid"] = d.pid.astype(int)
        rows.append(d[["pid", "season", "n_s", "seconds"]])
    d = pd.concat(rows)
    return d.groupby(["pid", "season"]).agg(poss=("n_s", "sum"), seconds=("seconds", "sum")).reset_index()


def nba_player_poss(raw_dir: str, season: str) -> pd.DataFrame | None:
    p = os.path.join(raw_dir, "LeagueDashPlayerStats", f"{season}_Advanced_PerGame.json")
    if not os.path.exists(p):
        return None
    rows = result_set(read_json(p))
    d = pd.DataFrame(rows)[["PLAYER_ID", "GP", "MIN", "POSS"]].rename(columns={"PLAYER_ID": "pid"})
    d["season"] = season
    return d


def main(argv=None):
    cfg = load_config()
    out = cfg["processed_dir"]
    stints = pd.read_parquet(os.path.join(out, "stints.parquet"))
    games = pd.read_parquet(os.path.join(out, "games.parquet"))
    tg = pd.read_parquet(os.path.join(out, "team_games.parquet"))
    L = []
    P = L.append
    P("# Validation summary\n")
    P(f"Games built: {len(games)}; stints: {len(stints)} ({len(stints) / len(games):.1f} per game)\n")

    # --- per-season pipeline table (mirrors Table 1 of the milestone) ---
    P("## Pipeline output by season\n")
    rows = []
    for season, g in games.groupby("season"):
        s = stints[stints.season == season]
        kept = s[s.n_s > 0]
        rows.append(dict(
            season=season, games=len(g), stints=len(s), per_game=round(len(s) / len(g), 1),
            zero_poss=int((s.n_s == 0).sum()), kept=len(kept),
            mean_poss=round(kept.n_s.mean(), 2), median_poss=round(kept.n_s.median(), 2),
            le2_poss=f"{(kept.n_s <= 2).mean() * 100:.1f}%", garbage=int(kept.garbage_time.sum()),
            players=len(set(",".join(kept.home_players).split(",")) | set(",".join(kept.away_players).split(","))),
            lineups=len(set(kept.home_players) | set(kept.away_players)),
            home_margin=round(float((kept.y_s * kept.n_s).sum() / kept.n_s.sum()), 2),
            rotation_bad=int(((g.rotation_ok_home == 0) | (g.rotation_ok_away == 0)).sum()),
            five_fail=int((g.five_ok == 0).sum()), lineup_errors=int(g.n_lineup_errors.sum()),
        ))
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    # --- final score check ---
    P("## Final-score check\n")
    box_pts = tg.pivot(index="game_id", columns="side", values="box_PTS")
    gg = games.set_index("game_id").join(box_pts.rename(columns={"home": "box_home", "away": "box_away"}))
    gg["stint_home"] = stints.groupby("game_id").pts_home.sum()
    gg["stint_away"] = stints.groupby("game_id").pts_away.sum()
    bad = gg[(gg.pts_home != gg.box_home) | (gg.pts_away != gg.box_away) | (gg.stint_home != gg.pts_home) | (gg.stint_away != gg.pts_away)]
    P(f"Games whose stint points do not sum to the box-score final: {len(bad)}\n")
    if len(bad):
        P(bad[["season", "pts_home", "box_home", "pts_away", "box_away", "stint_home", "stint_away"]].to_markdown() + "\n")

    # --- five-player check ---
    P("## Five-player check\n")
    P(f"Games with a stint that does not have exactly five players per side: {int((games.five_ok == 0).sum())}\n")
    P(f"Games with inconsistent GameRotation data (rebuilt from play-by-play): {int(((games.rotation_ok_home == 0) | (games.rotation_ok_away == 0)).sum())}\n")
    P(f"Lineup errors logged (substitution of a player not on the floor etc.): {int(games.n_lineup_errors.sum())} in {int((games.n_lineup_errors > 0).sum())} games\n")

    # --- possession check ---
    P("## Possession check (play-by-play count vs box-score estimate)\n")
    pc = cfg["possessions"]
    tg = tg.dropna(subset=["box_FGA"]).copy()
    tg["est"] = possession_estimate(tg, pc["ft_coef"])
    tg["diff"] = tg.pbp_POSS - tg.est
    tg["diff_wo_period_end"] = tg.pbp_POSS - tg.pbp_PERIOD_END_POSS - tg.est
    P(f"Team-games: {len(tg)}. Estimate = FGA - (OREB + live team OREB) + TOV + {pc['ft_coef']} FTA. "
      f"Configured offset {pc['offset']}, tolerance {pc['tolerance']}.\n")
    desc = pd.DataFrame({
        "pbp - estimate": tg["diff"].describe(),
        "pbp - estimate, excluding period-end possessions": tg["diff_wo_period_end"].describe(),
    }).T
    P(desc.round(3).to_markdown() + "\n")
    P("Decomposition of the offset (mean per team-game):\n")
    P(pd.DataFrame({
        "period-end possessions": [tg.pbp_PERIOD_END_POSS.mean()],
        "residual (diff - period_end)": [tg.diff_wo_period_end.mean()],
        "FTA": [tg.box_FTA.mean()], "FT trips (2-3 shots)": [tg.pbp_TRIPS.mean()], "and-ones": [tg.pbp_AND1.mean()],
        "live team OREB": [tg.pbp_TEAM_OREB.mean()], "dead-ball team rebounds": [tg.pbp_DEADBALL_REB.mean()],
        "empty period-end possessions (not counted)": [tg.pbp_EMPTY_END.mean()],
    }).round(3).to_markdown(index=False) + "\n")
    by_season = tg.groupby("season").agg(mean_diff=("diff", "mean"), sd=("diff", "std"),
                                         mean_wo_pe=("diff_wo_period_end", "mean"), sd_wo_pe=("diff_wo_period_end", "std")).round(3)
    P(by_season.to_markdown() + "\n")
    for name, col, centre in (("raw", "diff", 0.0), ("configured offset", "diff", pc["offset"]),
                              ("re-centred on the measured mean", "diff", tg["diff"].mean())):
        frac = (np.abs(tg[col] - centre) > pc["tolerance"]).mean()
        P(f"- Outside tolerance {pc['tolerance']} ({name}, centre {centre:.2f}): {frac * 100:.2f}% of team-games\n")
    flagged = tg[np.abs(tg["diff"] - pc["offset"]) > pc["tolerance"]]
    P(f"\nTeam-games flagged with the configured offset: {len(flagged)} ({len(flagged.game_id.unique())} games); "
      "written to data/processed/possession_flags.csv.\n")
    flagged[["game_id", "season", "team_id", "pbp_POSS", "est", "diff", "pbp_PERIOD_END_POSS", "box_FTA", "pbp_TEAM_OREB"]].to_csv(
        os.path.join(out, "possession_flags.csv"), index=False)
    # box-score agreement for the raw counts (should be exact)
    P("\nRaw-count agreement with the game log (team-games with any difference):\n")
    P(pd.DataFrame({k: [int((tg[f"pbp_{k}"] != tg[f"box_{k}"]).sum())] for k in ("FGA", "FGM", "FG3A", "FTA", "TOV", "PTS")}).to_markdown(index=False) + "\n")
    P("OREB: box-score OREB counts player rebounds only; play-by-play player OREB differs from the box in "
      f"{int((tg.pbp_OREB != tg.box_OREB).sum())} team-games.\n")

    # --- player possessions vs NBA advanced stats ---
    P("## Player-season possessions vs stats.nba.com (independent check of lineups x possessions)\n")
    pp = player_possessions(stints[stints.n_s > 0])
    rows = []
    for season in sorted(stints.season.unique()):
        nba = nba_player_poss(cfg["raw_dir"], season)
        if nba is None:
            rows.append(dict(season=season, note="no LeagueDashPlayerStats file")); continue
        m = pp[pp.season == season].merge(nba, on=["pid", "season"], how="inner")
        m = m[m.POSS >= 500]
        ratio = m.poss / m.POSS
        minutes_ratio = (m.seconds / 60) / m.MIN.where(m.MIN > 0) / m.GP.where(m.GP > 0)
        rows.append(dict(season=season, players=len(m), median_ratio=round(ratio.median(), 4),
                         p05=round(ratio.quantile(0.05), 4), p95=round(ratio.quantile(0.95), 4),
                         mean_abs_pct=f"{(ratio - 1).abs().mean() * 100:.2f}%",
                         minutes_median_ratio=round(minutes_ratio.median(), 4)))
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")
    P("`median_ratio` is our possessions on the floor (average of both teams) divided by the league's POSS "
      "for players with at least 500 POSS; `minutes_median_ratio` compares our on-floor seconds with MIN x GP.\n")

    txt = "\n".join(L)
    os.makedirs(os.path.join(cfg["_root"], "reports"), exist_ok=True)
    with open(os.path.join(cfg["_root"], "reports", "validation_summary.md"), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
