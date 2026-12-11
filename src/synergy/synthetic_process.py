"""Planted process synergy: can the process model recover a known offence-lineup interaction?

    python -m synergy.synthetic_process [--fracs 0.03 0.1] [--seed 0]

For each metric k, Y_syn_k = ridge fit (train) + s_k(offence lineup) + eps, where s_k is a fixed random
bilinear interaction of the five offensive players' features (sum_{i<j} x_i' W_k x_j, which no
additive offence/defence model can represent), scaled to a weighted s.d. of `frac` in standardised
units (frac = share of the stint-level s.d. of the metric), and eps ~ N(0, sigma_k^2 / w) calibrated
to the ridge's training residual. Writes data/results/synthetic_process.pt with Y_syn_<frac>, S_<frac>.
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np
import torch

from .io import load_config
from .process import fit_process_ridge
from .train_process import LAMS, load_data


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--fracs", nargs="*", type=float, default=[0.03, 0.1])
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args(argv)
    cfg = load_config()
    data, _ = load_data(cfg, None)
    rng = np.random.default_rng(a.seed)
    P, K = len(data["players"]), data["Y"].size(1)
    split = data["split"].numpy()
    theta, lams, D = fit_process_ridge(data, P, split == 0, LAMS, select=split == 1)
    base = D @ theta
    w = data["w"].numpy().astype(np.float64)
    Y = data["Y"].numpy().astype(np.float64)
    tr = split == 0
    resid_wmse = (w[tr, None] * (Y[tr] - base[tr]) ** 2).sum(0) / w[tr].sum()
    sigma = np.sqrt(resid_wmse * w.sum() / len(w))

    X = data["X"].numpy()[:, :26]
    d = X.shape[1]
    E = int(data["num_edges"]); node_idx, edge_idx = data["node_idx"].numpy(), data["edge_idx"].numpy()
    S_edge = np.zeros((E, d)); np.add.at(S_edge, edge_idx, X[node_idx])
    s_raw = np.zeros((E, K))
    for k in range(K):
        W = rng.normal(size=(d, d)) / d
        diag = np.zeros(E); np.add.at(diag, edge_idx, np.einsum("ij,jk,ik->i", X[node_idx], W, X[node_idx]))
        s = 0.5 * (np.einsum("ij,jk,ik->i", S_edge, W, S_edge) - diag)
        s_raw[:, k] = s - s.mean()
    OFF = data["OFF"].numpy()
    planted_raw = s_raw[OFF]
    sd = np.sqrt((w[:, None] * planted_raw ** 2).sum(0) / w.sum())
    out = {"metrics": data["metrics"], "base": torch.tensor(base, dtype=torch.float32)}
    for frac in a.fracs:
        S = planted_raw * (frac / sd)
        eps = rng.normal(size=Y.shape) * sigma / np.sqrt(w)[:, None]
        tag = f"{frac:g}"
        out[f"S_{tag}"] = torch.tensor(S, dtype=torch.float32)
        out[f"Y_syn_{tag}"] = torch.tensor(base + S + eps, dtype=torch.float32)
        print(f"frac {tag}: planted sd {np.sqrt((w[:, None] * S ** 2).sum(0) / w.sum()).round(3)}  noise wRMSE {np.sqrt((w[:, None] * eps ** 2).sum(0) / w.sum()).round(3)}")
    p = os.path.join(cfg["_root"], "data", "results", "synthetic_process.pt")
    torch.save(out, p)
    print("wrote", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
