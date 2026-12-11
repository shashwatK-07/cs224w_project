"""Lineup-indicator ridge baseline (Josephs & Upton 2024, "hypergraph adjusted plus-minus").

    python -m synergy.lineup_ridge [--lam_lineup 500 1000 2000 ...] [--target file:col]

y_s = h*home + sum_A beta - sum_B beta + gamma_A - gamma_B, with a ridge penalty of `lam` on beta
(the RAPM value) and `lam_lineup` on gamma (one indicator per lineup-season). Solved by sparse
least squares on the sqrt(n_s)-weighted augmented system. Lineups never seen in training get
gamma = 0, so the model falls back to RAPM there. Writes preds_lineup_ridge.parquet.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.sparse.linalg import lsqr
import torch

from .io import load_config
from .train import SPLITS


def design(data, rows, P, L):
    n = len(rows)
    r = np.repeat(np.arange(n), 10)
    c = np.concatenate([data["PA"][rows].numpy(), data["PB"][rows].numpy()], axis=1).ravel()
    v = np.concatenate([np.ones((n, 5)), -np.ones((n, 5))], axis=1).ravel()
    Xp = sp.csr_matrix((v, (r, c)), shape=(n, P))
    Xh = sp.csr_matrix(data["home"][rows].numpy()[:, None])
    r2 = np.repeat(np.arange(n), 2)
    c2 = np.stack([data["A"][rows].numpy(), data["B"][rows].numpy()], axis=1).ravel()
    v2 = np.tile([1.0, -1.0], n)
    Xl = sp.csr_matrix((v2, (r2, c2)), shape=(n, L))
    return sp.hstack([Xp, Xh, Xl]).tocsr()


def fit(data, rows, lam, lam_lineup):
    P, L = len(data["players"]), int(data["num_edges"])
    X = design(data, rows, P, L)
    w = np.sqrt(data["n"][rows].numpy().astype(np.float64))
    y = data["y"][rows].numpy().astype(np.float64)
    Xw = sp.diags(w) @ X
    pen = sp.diags(np.concatenate([np.full(P, np.sqrt(lam)), [0.0], np.full(L, np.sqrt(lam_lineup))]))
    A = sp.vstack([Xw, pen]).tocsr()
    b = np.concatenate([w * y, np.zeros(P + 1 + L)])
    sol = lsqr(A, b, atol=1e-8, btol=1e-8, iter_lim=3000)[0]
    return sol, X


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--lam", type=float, default=2000.0)
    ap.add_argument("--lam_lineup", nargs="*", type=float, default=[250, 500, 1000, 2000, 4000, 8000])
    ap.add_argument("--target", default=None)
    ap.add_argument("--name", default="lineup_ridge")
    a = ap.parse_args(argv)
    cfg = load_config()
    data = torch.load(os.path.join(cfg["processed_dir"], "hypergraph.pt"), weights_only=False)
    name = a.name
    if a.target:
        f, col = a.target.split(":")
        data["y"] = torch.tensor(pd.read_parquet(f if os.path.isabs(f) else os.path.join(cfg["_root"], f))[col].to_numpy(np.float32))
        name += "_" + col
    idx = {s: torch.nonzero(data["split"] == i).squeeze(1).numpy() for i, s in enumerate(SPLITS)}
    P, L = len(data["players"]), int(data["num_edges"])
    all_rows = np.arange(len(data["y"]))
    X_all = design(data, all_rows, P, L)
    n, y = data["n"].numpy(), data["y"].numpy()

    def wrmse(rows, yhat):
        return float(np.sqrt((n[rows] * (y[rows] - yhat[rows]) ** 2).sum() / n[rows].sum()))

    best = None
    for ll in a.lam_lineup:
        sol, _ = fit(data, idx["train"], a.lam, ll)
        yhat = X_all @ sol
        v = wrmse(idx["val"], yhat)
        print(f"lam_lineup {ll:g}: val wRMSE {v:.4f}")
        if best is None or v < best[0]:
            best = (v, ll, sol, yhat)
    v, ll, sol, yhat = best
    gamma = sol[P + 1:]
    synergy = gamma[data["A"].numpy()] - gamma[data["B"].numpy()]
    preds = pd.DataFrame({"row": all_rows, "split": [SPLITS[i] for i in data["split"].numpy()], "y_hat": yhat, "synergy": synergy})
    out = os.path.join(cfg["_root"], "data", "results")
    os.makedirs(out, exist_ok=True)
    preds.to_parquet(os.path.join(out, f"preds_{name}.parquet"), index=False)
    metrics = {"name": name, "lam": a.lam, "lam_lineup": ll, "best_val": v, **{f"wrmse_{s}": wrmse(idx[s], yhat) for s in SPLITS},
               "h": float(sol[P]), "beta_sd": float(sol[:P].std()), "gamma_sd_train_lineups": float(gamma[np.unique(np.concatenate([data["A"][idx["train"]].numpy(), data["B"][idx["train"]].numpy()]))].std())}
    with open(os.path.join(out, f"metrics_{name}.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in metrics.items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
