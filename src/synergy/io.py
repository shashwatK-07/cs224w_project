"""Raw-file loaders. Every function reads the cached JSON written by the scraper."""
from __future__ import annotations

import json
import os
from functools import lru_cache

import yaml

PKG_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def load_config(path: str | None = None) -> dict:
    path = path or os.path.join(PKG_ROOT, "config.yaml")
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    cfg["_root"] = os.path.dirname(os.path.abspath(path))
    cfg["raw_dir"] = os.path.normpath(os.path.join(cfg["_root"], cfg["raw_dir"]))
    cfg["processed_dir"] = os.path.normpath(os.path.join(cfg["_root"], cfg["processed_dir"]))
    return cfg


def read_json(path: str):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def result_set(d: dict, name: str | None = None) -> list[dict]:
    """Turn an nba_api resultSet into a list of row dicts."""
    sets = d["resultSets"]
    rs = sets[0] if name is None else next(s for s in sets if s["name"] == name)
    h = rs["headers"]
    return [dict(zip(h, r)) for r in rs["rowSet"]]


def list_game_ids(raw_dir: str) -> list[str]:
    pbp = {f[:-5] for f in os.listdir(os.path.join(raw_dir, "PlayByPlayV3")) if f.endswith(".json")}
    rot = {f[:-5] for f in os.listdir(os.path.join(raw_dir, "GameRotation")) if f.endswith(".json")}
    missing = pbp ^ rot
    if missing:
        raise RuntimeError(f"{len(missing)} games have only one of PlayByPlayV3/GameRotation: {sorted(missing)[:10]}")
    return sorted(pbp)


def season_of_game(game_id: str, cfg: dict) -> str:
    """Regular-season ids are 002YY....; Cup finals are listed in the config."""
    if game_id in cfg["cup_finals"]:
        return cfg["cup_finals"][game_id]
    if game_id.startswith("002"):
        yy = int(game_id[3:5])
        return f"20{yy:02d}-{yy + 1:02d}"
    raise ValueError(f"unknown game id pattern: {game_id}")


@lru_cache(maxsize=None)
def game_log(raw_dir: str, season: str) -> dict[str, dict]:
    """Team-game rows keyed by (game_id, team_id)."""
    rows = result_set(read_json(os.path.join(raw_dir, "LeagueGameLog", f"{season}_RegularSeason.json")))
    return {(r["GAME_ID"], r["TEAM_ID"]): r for r in rows}


def load_pbp(raw_dir: str, game_id: str) -> list[dict]:
    return read_json(os.path.join(raw_dir, "PlayByPlayV3", f"{game_id}.json"))["game"]["actions"]


def load_rotation(raw_dir: str, game_id: str) -> dict:
    """Returns {"home": team_id, "away": team_id, "rows": [row dicts with 'side']}."""
    d = read_json(os.path.join(raw_dir, "GameRotation", f"{game_id}.json"))
    out = {"rows": []}
    for name, side in (("HomeTeam", "home"), ("AwayTeam", "away")):
        rows = result_set(d, name)
        if not rows:
            raise RuntimeError(f"{game_id}: GameRotation {name} is empty")
        out[side] = rows[0]["TEAM_ID"]
        for r in rows:
            r["side"] = side
        out["rows"].extend(rows)
    return out


def load_box(raw_dir: str, game_id: str) -> dict | None:
    p = os.path.join(raw_dir, "BoxScoreTraditionalV3", f"{game_id}.json")
    if not os.path.exists(p):
        return None
    d = read_json(p)
    return d.get("boxScoreTraditional", d)


@lru_cache(maxsize=None)
def player_index(raw_dir: str) -> list[dict]:
    fn = next(f for f in os.listdir(os.path.join(raw_dir, "PlayerIndex")) if f.endswith(".json"))
    return result_set(read_json(os.path.join(raw_dir, "PlayerIndex", fn)))
