"""RAPM baseline (milestone Listing 3) on the modelling table.

    python -m synergy.rapm [--seasons 2021-22 ...] [--lams 500 1000 2000 4000 ...]

Fits y_s = h * home_s + sum_{i in A} beta_i - sum_{j in B} beta_j by possession-weighted ridge
(penalty on beta only), selects lambda on the validation games, and reports possession-weighted
RMSE on validation, held-out games (test 1), the held-out season (test 2) and unseen lineups
(test 3), against the intercept-only model.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd

from .io import load_config


def lineup_index(st: pd.DataFrame, player_ix: dict[int, int]) -> tuple[np.ndarray, np.ndarray]:
    """(n, 10) player column indices (-1 for players unseen in training) and signs (+1 home, -1 away)."""
    home = np.array([[player_ix.get(int(p), -1) for p in s.split(",")] for s in st.home_players])
    away = np.array([[player_ix.get(int(p), -1) for p in s.split(",")] for s in st.away_players])
    idx = np.concatenate([home, away], axis=1)
    sign = np.concatenate([np.ones_like(home), -np.ones_like(away)], axis=1)
    return idx, sign


def fit_rapm(st: pd.DataFrame, lam: float) -> dict:
    """Weighted ridge via the normal equations, built from the sparse design."""
    players = sorted({int(p) for s in pd.concat([st.home_players, st.away_players]) for p in s.split(",")})
    player_ix = {p: i for i, p in enumerate(players)}
    P = len(players)
    idx, sign = lineup_index(st, player_ix)
    w, y, home = st.n_s.to_numpy(float), st.y_s.to_numpy(float), st.home_s.to_numpy(float)
    # Gram matrix X'WX over [players | intercept]: each row has 10 nonzeros.
    G = np.zeros((P + 1, P + 1))
    a, b = np.repeat(idx, 10, axis=1), np.tile(idx, (1, 10))
    vals = np.repeat(sign, 10, axis=1) * np.tile(sign, (1, 10)) * w[:, None]
    np.add.at(G, (a.ravel(), b.ravel()), vals.ravel())
    cross = (sign * (w * home)[:, None])
    np.add.at(G, (idx.ravel(), np.full(idx.size, P)), cross.ravel())
    np.add.at(G, (np.full(idx.size, P), idx.ravel()), cross.ravel())
    G[P, P] = (w * home * home).sum()
    rhs = np.zeros(P + 1)
    np.add.at(rhs, idx.ravel(), (sign * (w * y)[:, None]).ravel())
    rhs[P] = (w * y * home).sum()
    G[np.arange(P), np.arange(P)] += lam          # ridge on beta only, not on h
    sol = np.linalg.solve(G, rhs)
    return {"beta": sol[:P], "h": sol[P], "player_ix": player_ix, "lam": lam}


def predict(model: dict, st: pd.DataFrame) -> np.ndarray:
    idx, sign = lineup_index(st, model["player_ix"])
    beta = np.append(model["beta"], 0.0)          # index -1: player unseen in training
    return model["h"] * st.home_s.to_numpy(float) + (beta[idx] * sign).sum(axis=1)


def weighted_rmse(y, yhat, w) -> float:
    """Possession-weighted RMSE, the project's headline metric."""
    return float(np.sqrt((w * (y - yhat) ** 2).sum() / w.sum()))


def evaluate(st: pd.DataFrame, lams: list[float]) -> pd.DataFrame:
    tr, va = st[st.split == "train"], st[st.split == "val"]
    sets = {"validation": va, "test 1 (games)": st[st.split == "test_games"], "test 2 (season)": st[st.split == "test_season"]}
    sets["test 3 (unseen lineups)"] = st[st.split.isin(["test_games", "test_season"]) & st.any_unseen]
    rows = []
    mean = float((tr.y_s * tr.n_s).sum() / tr.n_s.sum())
    rows.append({"model": "intercept only", **{k: weighted_rmse(v.y_s, np.full(len(v), mean), v.n_s) for k, v in sets.items() if len(v)}})
    best, best_val = None, np.inf
    for lam in lams:
        m = fit_rapm(tr, lam)
        r = weighted_rmse(va.y_s, predict(m, va), va.n_s)
        rows.append({"model": f"RAPM (lam={lam:g})", "validation": r})
        if r < best_val:
            best, best_val = m, r
    rows.append({"model": f"RAPM best (lam={best['lam']:g})", **{k: weighted_rmse(v.y_s, predict(best, v), v.n_s) for k, v in sets.items() if len(v)}})
    tab = pd.DataFrame(rows)
    tab.attrs["h"] = best["h"]
    tab.attrs["beta_sd"] = float(np.std(best["beta"]))
    tab.attrs["unseen_frac"] = {k: float(v.any_unseen.mean()) for k, v in sets.items() if len(v)}
    return tab


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--seasons", nargs="*", default=None, help="restrict to these seasons (e.g. 2021-22 to mirror the milestone)")
    ap.add_argument("--lams", nargs="*", type=float, default=[250, 500, 1000, 2000, 4000, 8000, 16000, 32000])
    a = ap.parse_args(argv)
    cfg = load_config()
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet"))
    if a.seasons:
        st = st[st.season.isin(a.seasons)]
    tab = evaluate(st, a.lams)
    pd.set_option("display.width", 200)
    print(tab.round(3).to_string(index=False))
    print(f"home-court h = {tab.attrs['h']:+.2f} per 100, beta sd = {tab.attrs['beta_sd']:.2f}, unseen-lineup share: "
          + ", ".join(f"{k}: {v:.1%}" for k, v in tab.attrs["unseen_frac"].items()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
