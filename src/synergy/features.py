"""Player-season node features (milestone Sec. 2, "Node features").

    python -m synergy.features

Each node is a player-season (p, t) with 26 features from season t-1:
  11 per-100-possession volume statistics, 4 shooting efficiencies, 4 role rates, minutes per game
  and games played, height and age, and a 3-way multi-hot position (G / F / C).
Players with no prior season or under `min_prior_minutes` prior minutes are flagged
no_prior_stats and receive the average statistics of such players, computed from the training
seasons only. Features are z-scored with training-season means and standard deviations.
Writes nodes.parquet (raw f_* columns, z-scored z_* columns, flag) and node_feature_names.txt.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

from .io import load_config, player_index, read_json, result_set

VOLUME = ["PTS", "FGA", "FG3A", "FTA", "OREB", "DREB", "AST", "TOV", "STL", "BLK", "PF"]
EFFICIENCY = ["FG_PCT", "FG3_PCT", "FT_PCT", "TS_PCT"]
ROLE = ["USG_PCT", "AST_PCT", "REB_PCT", "PIE"]
PLAYING = ["MIN_PG", "GP"]
BIO = ["HEIGHT_IN", "AGE"]
POSITION = ["POS_G", "POS_F", "POS_C"]
FEATURES = VOLUME + EFFICIENCY + ROLE + PLAYING + BIO + POSITION
assert len(FEATURES) == 26


def prev_season(season: str) -> str:
    y = int(season[:4]) - 1
    return f"{y}-{(y + 1) % 100:02d}"


def _load(raw: str, sub: str, fn: str) -> pd.DataFrame | None:
    p = os.path.join(raw, sub, fn)
    return pd.DataFrame(result_set(read_json(p))) if os.path.exists(p) else None


def season_stats(raw: str, season: str) -> pd.DataFrame | None:
    """One row per player with the 21 statistical features for `season`."""
    per100 = _load(raw, "LeagueDashPlayerStats", f"{season}_Base_Per100Possessions.json")
    adv = _load(raw, "LeagueDashPlayerStats", f"{season}_Advanced_PerGame.json")
    tot = _load(raw, "LeagueDashPlayerStats", f"{season}_Base_Totals.json")
    if per100 is None or adv is None or tot is None:
        return None
    d = per100[["PLAYER_ID"] + VOLUME + ["FG_PCT", "FG3_PCT", "FT_PCT"]].copy()
    d = d.merge(adv[["PLAYER_ID", "TS_PCT", "USG_PCT", "AST_PCT", "REB_PCT", "PIE", "MIN", "GP"]], on="PLAYER_ID")
    d = d.rename(columns={"MIN": "MIN_PG"})
    d = d.merge(tot[["PLAYER_ID", "MIN"]].rename(columns={"MIN": "MIN_TOTAL"}), on="PLAYER_ID")
    d["season"] = season
    return d


def bio_table(raw: str) -> pd.DataFrame:
    """Height (inches) and birth-year proxy from every LeagueDashPlayerBioStats file."""
    rows = []
    for fn in sorted(os.listdir(os.path.join(raw, "LeagueDashPlayerBioStats"))):
        if not fn.endswith(".json"):
            continue
        d = _load(raw, "LeagueDashPlayerBioStats", fn)
        d["season_year"] = int(fn[:4])
        rows.append(d[["PLAYER_ID", "PLAYER_HEIGHT_INCHES", "AGE", "season_year"]])
    b = pd.concat(rows)
    b["birth_year"] = b.season_year - b.AGE          # AGE is age at that season; good to within a year
    return b.groupby("PLAYER_ID").agg(HEIGHT_IN=("PLAYER_HEIGHT_INCHES", "max"), birth_year=("birth_year", "median")).reset_index()


def index_table(raw: str) -> pd.DataFrame:
    idx = pd.DataFrame(player_index(raw))

    def inches(h):
        try:
            ft, inc = str(h).split("-")
            return int(ft) * 12 + int(inc)
        except Exception:  # noqa: BLE001
            return np.nan

    d = pd.DataFrame({"PLAYER_ID": idx.PERSON_ID, "HEIGHT_IDX": idx.HEIGHT.map(inches), "POSITION": idx.POSITION.fillna("")})
    for p in "GFC":
        d[f"POS_{p}"] = d.POSITION.str.contains(p).astype(int)
    return d


def build_nodes(cfg: dict) -> pd.DataFrame:
    raw, out = cfg["raw_dir"], cfg["processed_dir"]
    st = pd.read_parquet(os.path.join(out, "stints_model.parquet"))
    nodes = []
    for side in ("home", "away"):
        d = st[[f"{side}_players", "season"]].copy()
        d["pid"] = d[f"{side}_players"].str.split(",")
        nodes.append(d.explode("pid")[["pid", "season"]])
    nodes = pd.concat(nodes).drop_duplicates().astype({"pid": int}).sort_values(["season", "pid"]).reset_index(drop=True)
    nodes["node_id"] = np.arange(len(nodes))
    nodes["prev_season"] = nodes.season.map(prev_season)

    stats = pd.concat([s for s in (season_stats(raw, ps) for ps in nodes.prev_season.unique()) if s is not None])
    stats = stats.rename(columns={"PLAYER_ID": "pid", "season": "prev_season"})
    nodes = nodes.merge(stats, on=["pid", "prev_season"], how="left")
    nodes["no_prior_stats"] = (nodes.MIN_TOTAL.isna() | (nodes.MIN_TOTAL < cfg["features"]["min_prior_minutes"])).astype(int)

    bio = bio_table(raw).rename(columns={"PLAYER_ID": "pid"})
    idx = index_table(raw).rename(columns={"PLAYER_ID": "pid"})
    nodes = nodes.merge(bio, on="pid", how="left").merge(idx, on="pid", how="left")
    nodes["HEIGHT_IN"] = nodes.HEIGHT_IN.fillna(nodes.HEIGHT_IDX)
    nodes["AGE"] = nodes.season.str[:4].astype(int) - nodes.birth_year
    for p in POSITION:
        nodes[p] = nodes[p].fillna(0).astype(int)

    train = nodes.season.isin(cfg["seasons"]["train"])
    stat_cols = VOLUME + EFFICIENCY + ROLE + PLAYING
    # Flagged players: the average of flagged training-season players who do have a (short) prior season.
    flagged_mean = nodes.loc[train & (nodes.no_prior_stats == 1), stat_cols].mean()
    nodes.loc[nodes.no_prior_stats == 1, stat_cols] = nodes.loc[nodes.no_prior_stats == 1, stat_cols].fillna(flagged_mean)
    nodes.loc[nodes.no_prior_stats == 1, stat_cols] = flagged_mean.values   # same vector for every flagged node
    # Bio fall-backs (very rare): training-season means.
    for c in BIO:
        nodes[c] = nodes[c].fillna(nodes.loc[train, c].mean())

    raw_cols = {c: f"f_{c}" for c in FEATURES}
    nodes = nodes.rename(columns=raw_cols)
    mu = nodes.loc[train, list(raw_cols.values())].mean()
    sd = nodes.loc[train, list(raw_cols.values())].std().replace(0, 1.0)
    for c in FEATURES:
        nodes[f"z_{c}"] = (nodes[f"f_{c}"] - mu[f"f_{c}"]) / sd[f"f_{c}"]
    keep = ["node_id", "pid", "season", "prev_season", "no_prior_stats"] + list(raw_cols.values()) + [f"z_{c}" for c in FEATURES]
    return nodes[keep]


def main(argv=None):
    cfg = load_config()
    nodes = build_nodes(cfg)
    out = cfg["processed_dir"]
    nodes.to_parquet(os.path.join(out, "nodes.parquet"), index=False)
    with open(os.path.join(out, "node_feature_names.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(FEATURES) + "\n")
    print(nodes.groupby("season").agg(nodes=("pid", "size"), no_prior=("no_prior_stats", "mean")).round(3).to_string())
    print("nan cells in z features:", int(nodes[[f"z_{c}" for c in FEATURES]].isna().sum().sum()))
    print(f"wrote {len(nodes)} nodes -> {out}/nodes.parquet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
