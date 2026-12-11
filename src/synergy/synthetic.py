"""Semi-synthetic targets with a planted, known synergy (milestone Sec. 4 and 6).

    python -m synergy.synthetic [--scales 3 1] [--seed 0]

Keeps the real lineups, possessions and splits, and replaces the target with
    y_syn = RAPM(train fit on the real target) + s(A) - s(B) + eps,
where s(e) is a fixed random bilinear interaction of the five players' features
(sum_{i<j} x_i' W x_j, which no additive player model can represent), scaled so that the
possession-weighted s.d. of s(A) - s(B) is `scale` points per 100, and eps ~ N(0, sigma^2 / n_s)
with sigma set so that the noise alone gives a weighted RMSE of about 100, as in the real data.
Writes data/results/synthetic.parquet with y_syn_<scale>, s_planted_<scale> and y_rapm_base.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import pandas as pd
import torch

from .io import load_config
from .rapm import fit_rapm, predict


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--scales", nargs="*", type=float, default=[3.0, 1.0])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    cfg = load_config()
    rng = np.random.default_rng(a.seed)
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet")).reset_index(drop=True)
    data = torch.load(os.path.join(cfg["processed_dir"], "hypergraph.pt"), weights_only=False)
    m = fit_rapm(st[st.split == "train"], 2000.0)
    base = predict(m, st)
    X = data["X"].numpy()[:, :26]
    d = X.shape[1]
    W = rng.normal(size=(d, d)) / d
    # lineup embeddings via incidence: s(e) = sum_{i<j} x_i' W x_j = 0.5 * (S' W S - sum_i x_i' W x_i)
    E = int(data["num_edges"]); node_idx, edge_idx = data["node_idx"].numpy(), data["edge_idx"].numpy()
    S = np.zeros((E, d)); np.add.at(S, edge_idx, X[node_idx])
    diag = np.zeros(E); np.add.at(diag, edge_idx, np.einsum("ij,jk,ik->i", X[node_idx], W, X[node_idx]))
    s_raw = 0.5 * (np.einsum("ij,jk,ik->i", S, W, S) - diag)
    s_raw = s_raw - s_raw.mean()
    A, B, n = data["A"].numpy(), data["B"].numpy(), st.n_s.to_numpy()
    diff = s_raw[A] - s_raw[B]
    sd = np.sqrt((n * diff ** 2).sum() / n.sum())
    sigma = 100.0 * np.sqrt(n.sum() / len(n))
    out = pd.DataFrame({"row": np.arange(len(st)), "y_rapm_base": base})
    for scale in a.scales:
        s = s_raw * (scale / sd)
        planted = s[A] - s[B]
        eps = rng.normal(size=len(n)) * sigma / np.sqrt(n)
        tag = f"{scale:g}"
        out[f"s_planted_{tag}"] = planted
        out[f"y_syn_{tag}"] = base + planted + eps
        print(f"scale {tag}: planted sd {np.sqrt((n * planted ** 2).sum() / n.sum()):.2f}, "
              f"noise wRMSE {np.sqrt((n * eps ** 2).sum() / n.sum()):.1f}, target wRMSE about RAPM {np.sqrt((n * (out[f'y_syn_{tag}'] - base) ** 2).sum() / n.sum()):.1f}")
    p = os.path.join(cfg["_root"], "data", "results", "synthetic.parquet")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    out.to_parquet(p, index=False)
    print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
