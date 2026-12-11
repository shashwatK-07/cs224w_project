"""Game-level splits and unseen-lineup flags (milestone Listing 2).

    python -m synergy.splits

Reads stints.parquet / games.parquet, keeps modelling stints (five players a side, n_s > 0),
assigns every game of a training season to train / val / test_games with the configured seed,
and every game of a test season to test_season. Writes stints_model.parquet.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd

from .io import load_config


def assign_splits(st: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    sp = cfg["splits"]
    rng = np.random.default_rng(sp["seed"])
    game_split: dict[str, str] = {}
    for season in cfg["seasons"]["train"]:
        games = np.array(sorted(st.loc[st.season == season, "game_id"].unique()))
        games = games[rng.permutation(len(games))]
        n_val = round(sp["val_frac"] * len(games))
        n_test = round(sp["test_frac"] * len(games))
        for g in games[:n_val]:
            game_split[g] = "val"
        for g in games[n_val:n_val + n_test]:
            game_split[g] = "test_games"
        for g in games[n_val + n_test:]:
            game_split[g] = "train"
    for season in cfg["seasons"]["test"]:
        for g in st.loc[st.season == season, "game_id"].unique():
            game_split[g] = "test_season"
    st = st.copy()
    st["split"] = st.game_id.map(game_split)
    if st.split.isna().any():
        raise RuntimeError(f"games without a split: {sorted(st[st.split.isna()].game_id.unique())[:5]}")
    train = st[st.split == "train"]
    seen = set(train.home_players) | set(train.away_players)      # lineups as sorted player-id strings
    st["home_unseen"] = ~st.home_players.isin(seen)
    st["away_unseen"] = ~st.away_players.isin(seen)
    st["any_unseen"] = st.home_unseen | st.away_unseen
    return st


def modelling_table(cfg: dict) -> pd.DataFrame:
    out = cfg["processed_dir"]
    st = pd.read_parquet(os.path.join(out, "stints.parquet"))
    games = pd.read_parquet(os.path.join(out, "games.parquet"))
    ok_games = set(games.loc[(games.five_ok == 1) & (games.n_lineup_errors == 0), "game_id"])
    st = st[st.game_id.isin(ok_games)]
    if cfg["stints"]["drop_zero_possession"]:
        st = st[st.n_s > 0]
    return assign_splits(st.reset_index(drop=True), cfg)


def main(argv=None):
    cfg = load_config()
    st = modelling_table(cfg)
    path = os.path.join(cfg["processed_dir"], "stints_model.parquet")
    st.to_parquet(path, index=False)
    summary = st.groupby("split").agg(stints=("n_s", "size"), games=("game_id", "nunique"),
                                      possessions=("n_s", "sum"), unseen_frac=("any_unseen", "mean")).round(3)
    print(summary.to_string())
    print(f"wrote {len(st)} stints -> {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
