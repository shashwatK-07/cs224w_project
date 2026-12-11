"""Expected-points margin and per-team process targets (reports/model_summary.md, "Where a positive result is plausible").

    python -m synergy.process        # data/results/targets.parquet, data/processed/process.pt, reports/shot_buckets.md

Two lower-noise alternatives to the realised stint margin:

  * y_xpts: the margin in *expected* points per 100 possessions. Every field-goal attempt is worth its
    bucket's league make rate (fitted on training stints only) times its point value; every free throw
    is worth the league free-throw rate. Make-or-miss noise is removed, shot selection is kept.
    Written to targets.parquet, aligned row by row with stints_model.parquet, so train.py / evaluate.py
    use it through --target data/results/targets.parquet:y_xpts.
  * process.pt: one row per (stint, team on offence) with that team's per-100-possession profile:
    expected points, points, three-point attempts, free-throw attempts, turnovers, offensive
    rebounds and assisted field goals, standardised on training rows. Each row points at the offence
    and defence hyperedges and player indices of hypergraph.pt. Used by train_process.py.
"""
from __future__ import annotations

import os
import sys

import numpy as np
import pandas as pd
import scipy.sparse as sp
import torch

from .hypergraph import SPLIT_IDS
from .io import load_config
from .stints import BUCKETS

METRICS = ["xpts", "pts", "fg3a", "fta", "tov", "oreb", "ast"]
VALUE = {"three": 3, "deep3": 3}


def make_rates(st: pd.DataFrame, fit: np.ndarray) -> dict:
    rates = {}
    for b in BUCKETS:
        sa = st.loc[fit, [f"home_sa_{b}", f"away_sa_{b}"]].to_numpy().sum()
        sm = st.loc[fit, [f"home_sm_{b}", f"away_sm_{b}"]].to_numpy().sum()
        rates[b] = float(sm / sa)
    rates["ft"] = float(st.loc[fit, ["home_ftm", "away_ftm"]].to_numpy().sum() / st.loc[fit, ["home_fta", "away_fta"]].to_numpy().sum())
    return rates


def expected_points(st: pd.DataFrame, side: str, rates: dict) -> np.ndarray:
    x = st[f"{side}_fta"].to_numpy(float) * rates["ft"]
    for b in BUCKETS:
        x = x + st[f"{side}_sa_{b}"].to_numpy(float) * rates[b] * VALUE.get(b, 2)
    return x


def build(cfg: dict) -> tuple[pd.DataFrame, dict, dict]:
    out = cfg["processed_dir"]
    st = pd.read_parquet(os.path.join(out, "stints_model.parquet")).reset_index(drop=True)
    hg = torch.load(os.path.join(out, "hypergraph.pt"), weights_only=False)
    train = (st.split == "train").to_numpy()
    rates = make_rates(st, train)
    xh, xa = expected_points(st, "home", rates), expected_points(st, "away", rates)
    n = st.n_s.to_numpy(float)
    targets = pd.DataFrame({"row": np.arange(len(st)), "y_s": st.y_s.to_numpy(), "xpts_home": xh, "xpts_away": xa,
                            "y_xpts": 100.0 * (xh - xa) / n})

    parts = []
    for side, sign in (("home", 1.0), ("away", -1.0)):
        poss = st[f"poss_{side}"].to_numpy(float)
        keep = poss > 0
        raw = np.column_stack([xh if side == "home" else xa, st[f"pts_{side}"], st[f"{side}_fg3a"], st[f"{side}_fta"],
                               st[f"{side}_tov"], st[f"{side}_oreb"], st[f"{side}_ast"]]).astype(np.float64)
        Y = 100.0 * raw[keep] / poss[keep, None]
        ctx = hg["ctx"].clone()
        ctx[:, 8] *= sign                       # score margin from the offence's point of view
        parts.append(dict(
            stint=np.where(keep)[0], OFF=(hg["A"] if side == "home" else hg["B"])[keep], DEF=(hg["B"] if side == "home" else hg["A"])[keep],
            POFF=(hg["PA"] if side == "home" else hg["PB"])[keep], PDEF=(hg["PB"] if side == "home" else hg["PA"])[keep],
            off_home=sign * st.home_s.to_numpy(np.float32)[keep], w=poss[keep].astype(np.float32), Y=Y, ctx=ctx[keep],
        ))
    stint = np.concatenate([p["stint"] for p in parts])
    order = np.argsort(stint, kind="stable")
    cat = lambda k: (torch.cat([torch.as_tensor(p[k]) for p in parts])[order])  # noqa: E731
    Y = np.concatenate([p["Y"] for p in parts])[order]
    w = cat("w").numpy().astype(np.float64)
    split = st.split.map(SPLIT_IDS).to_numpy()[stint[order]]
    tr = split == SPLIT_IDS["train"]
    mean = (w[tr, None] * Y[tr]).sum(0) / w[tr].sum()
    sd = np.sqrt((w[tr, None] * (Y[tr] - mean) ** 2).sum(0) / w[tr].sum())
    data = dict(
        stint=torch.as_tensor(stint[order]), OFF=cat("OFF"), DEF=cat("DEF"), POFF=cat("POFF"), PDEF=cat("PDEF"),
        off_home=cat("off_home"), w=cat("w"), Y=torch.tensor(((Y - mean) / sd).astype(np.float32)),
        Y_mean=torch.tensor(mean, dtype=torch.float32), Y_sd=torch.tensor(sd, dtype=torch.float32), ctx=cat("ctx"),
        split=torch.as_tensor(split), season=hg["season"][torch.as_tensor(stint[order])], game_id=hg["game_id"][stint[order]],
        any_unseen=hg["any_unseen"][torch.as_tensor(stint[order])], metrics=METRICS, rates=rates,
    )
    return targets, data, rates


# ---------------------------------------------------------------- offence/defence ridge per metric
def process_design(data: dict, P: int) -> sp.csr_matrix:
    """Rows: process rows; columns: P offence coefficients, P defence coefficients, intercept, home."""
    N = len(data["w"])
    r = np.repeat(np.arange(N), 5)
    rows = np.concatenate([r, r, np.arange(N), np.arange(N)])
    cols = np.concatenate([data["POFF"].numpy().ravel(), P + data["PDEF"].numpy().ravel(),
                           np.full(N, 2 * P), np.full(N, 2 * P + 1)])
    vals = np.concatenate([np.ones(10 * N), np.ones(N), data["off_home"].numpy().astype(np.float64)])
    return sp.csr_matrix((vals, (rows, cols)), shape=(N, 2 * P + 2))


def fit_process_ridge(data: dict, P: int, fit: np.ndarray, lams: list[float], select: np.ndarray | None = None):
    """Weighted ridge on the offence/defence design, one penalty per metric chosen on `select` rows.

    Returns theta (2P+2, K), chosen lambdas (K,) and the design matrix.
    """
    D = process_design(data, P)
    w = data["w"].numpy().astype(np.float64)
    Y = data["Y"].numpy().astype(np.float64)
    Df = D[fit]
    Wf = sp.diags(w[fit])
    G = (Df.T @ Wf @ Df).toarray()
    r = Df.T @ (w[fit, None] * Y[fit])
    pen = np.ones(2 * P + 2); pen[-2:] = 0.0
    best_theta, best_lam, best_err = None, np.zeros(Y.shape[1]), np.full(Y.shape[1], np.inf)
    for lam in lams:
        theta = np.linalg.solve(G + lam * np.diag(pen), r)
        if select is None:
            return theta, np.full(Y.shape[1], lam), D
        pred = D[select] @ theta
        err = (w[select, None] * (Y[select] - pred) ** 2).sum(0) / w[select].sum()
        if best_theta is None:
            best_theta = theta.copy()
        better = err < best_err
        best_theta[:, better] = theta[:, better]
        best_lam[better] = lam
        best_err[better] = err[better]
    return best_theta, best_lam, D


def main(argv=None):
    cfg = load_config()
    targets, data, rates = build(cfg)
    res = os.path.join(cfg["_root"], "data", "results")
    os.makedirs(res, exist_ok=True)
    targets.to_parquet(os.path.join(res, "targets.parquet"), index=False)
    torch.save(data, os.path.join(cfg["processed_dir"], "process.pt"))
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet"))
    n = st.n_s.to_numpy(float)
    L = ["# Shot buckets and expected points\n",
         "League make rates per bucket, fitted on training stints only. Expected points per attempt = rate x value.\n",
         "| bucket | attempts (all stints) | make rate | value |", "|---|---|---|---|"]
    for b in BUCKETS:
        sa = int(st[[f"home_sa_{b}", f"away_sa_{b}"]].to_numpy().sum())
        L.append(f"| {b} | {sa:,} | {rates[b]:.3f} | {VALUE.get(b, 2)} |")
    L.append(f"| free throw | {int(st[['home_fta', 'away_fta']].to_numpy().sum()):,} | {rates['ft']:.3f} | 1 |")
    wsd = lambda v: float(np.sqrt((n * (v - np.average(v, weights=n)) ** 2).sum() / n.sum()))  # noqa: E731
    L.append("\n## Stint-level noise, possession-weighted s.d. of the per-100 margin\n")
    L.append(f"* realised points (y_s): {wsd(targets.y_s.to_numpy()):.1f}")
    L.append(f"* expected points (y_xpts): {wsd(targets.y_xpts.to_numpy()):.1f}")
    L.append(f"* weighted correlation between the two: {np.corrcoef(targets.y_s * np.sqrt(n), targets.y_xpts * np.sqrt(n))[0, 1]:.3f}\n")
    L.append("## Process targets (per 100 offensive possessions), training mean and stint-level weighted s.d.\n")
    L.append("| metric | mean | s.d. |"); L.append("|---|---|---|")
    for k, m, s in zip(METRICS, data["Y_mean"].tolist(), data["Y_sd"].tolist()):
        L.append(f"| {k} | {m:.1f} | {s:.1f} |")
    with open(os.path.join(cfg["_root"], "reports", "shot_buckets.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"process rows {len(data['w'])}  -> process.pt, targets.parquet")
    return 0


if __name__ == "__main__":
    sys.exit(main())
