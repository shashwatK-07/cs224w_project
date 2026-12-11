"""Compare saved process models against the offence/defence ridge, per metric.

    python -m synergy.evaluate_process [--include ...] [--baseline <run>] [--target file.pt:tag] [--out model_results_process.md]

Per metric: possession-weighted RMSE in natural units (per 100 offensive possessions); the paired
difference in weighted squared error vs the baseline as a percentage of the baseline's error, with a
95% interval from resampling whole games; the RMSE of offence lineups aggregated over at least 200
test possessions; the s.d. of the learned interaction term; and, for planted targets, the weighted
correlation between the learned and planted interaction on test rows.
"""
from __future__ import annotations

import argparse
import glob
import os
import sys

import numpy as np
import pandas as pd
import torch

from .io import load_config
from .process import fit_process_ridge
from .train_process import LAMS, load_data

SPLITS = ["train", "val", "test_games", "test_season"]


def boot_pct(game_id, w, e_model, e_base, reps=1000, seed=0):
    """(MSE_model - MSE_base) / MSE_base in percent, game-level bootstrap interval."""
    df = pd.DataFrame({"g": game_id, "dm": w * e_model ** 2, "dr": w * e_base ** 2})
    per = df.groupby("g")[["dm", "dr"]].sum()
    DM, DR = per.dm.to_numpy(), per.dr.to_numpy()
    point = 100 * (DM.sum() - DR.sum()) / DR.sum()
    rng = np.random.default_rng(seed)
    G = len(per)
    counts = rng.multinomial(G, np.full(G, 1 / G), size=reps)
    deltas = 100 * (counts @ (DM - DR)) / (counts @ DR)
    lo, hi = np.percentile(deltas, [2.5, 97.5])
    return point, lo, hi


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--include", nargs="*", default=None)
    ap.add_argument("--exclude", nargs="*", default=["smoke"])
    ap.add_argument("--baseline", default=None, help="run name (without preds_proc_) to compare against instead of the ridge")
    ap.add_argument("--target", default=None)
    ap.add_argument("--out", default="model_results_process.md")
    ap.add_argument("--reps", type=int, default=1000)
    a = ap.parse_args(argv)
    cfg = load_config()
    data, planted = load_data(cfg, a.target)
    P, K = len(data["players"]), data["Y"].size(1)
    metrics = data["metrics"]
    split = data["split"].numpy()
    theta, lams, D = fit_process_ridge(data, P, split == 0, LAMS, select=split == 1)
    ridge = D @ theta
    Y = data["Y"].numpy().astype(np.float64)
    w = data["w"].numpy().astype(np.float64)
    sd = data["Y_sd"].numpy().astype(np.float64)
    game_id = data["game_id"]
    tr = split == 0
    mean = (w[tr, None] * Y[tr]).sum(0) / w[tr].sum()
    ridge_name = "ridge (offence/defence, lam " + "/".join(f"{int(l)}" for l in lams) + ")"
    models = {"intercept only": (np.tile(mean, (len(w), 1)), None), ridge_name: (ridge, None)}
    res_dir = os.path.join(cfg["_root"], "data", "results")
    tag = a.target.split(":")[1] if a.target else None
    for p in sorted(glob.glob(os.path.join(res_dir, "preds_proc_*.parquet"))):
        name = os.path.basename(p)[len("preds_proc_"):-len(".parquet")]
        if a.include and not any(s in name for s in a.include):
            continue
        if any(s in name for s in a.exclude):
            continue
        if tag and not name.endswith("_syn" + tag):
            continue
        if not tag and "_syn" in name:
            continue
        d = pd.read_parquet(p).sort_values("row")
        models[name] = (d[[f"y_hat_{m}" for m in metrics]].to_numpy(), d[[f"syn_{m}" for m in metrics]].to_numpy())
    base_name = ridge_name
    if a.baseline:
        if a.baseline not in models:
            d = pd.read_parquet(os.path.join(res_dir, f"preds_proc_{a.baseline}.parquet")).sort_values("row")
            models[a.baseline] = (d[[f"y_hat_{m}" for m in metrics]].to_numpy(), d[[f"syn_{m}" for m in metrics]].to_numpy())
        base_name = a.baseline
    base = models[base_name][0]

    is_test = (split == 2) | (split == 3)
    sets = {"test 1 (games)": split == 2, "test 2 (season)": split == 3, "test 3 (unseen)": is_test & data["any_unseen"].numpy()}
    L = []; P_ = L.append
    P_(f"# Process-metric results{' (planted ' + a.target + ')' if a.target else ''}\n")
    P_("Targets are per 100 offensive possessions of the lineup on offence; one row per stint and side. "
       f"Paired differences are against **{base_name}**.\n")
    P_("## Possession-weighted RMSE on test 2 (2025-26), natural units\n")
    rows = []
    mk = split == 3
    for name, (yhat, syn) in models.items():
        r = {"model": name}
        for k, m in enumerate(metrics):
            r[m] = np.sqrt((w[mk] * ((Y[mk, k] - yhat[mk, k]) * sd[k]) ** 2).sum() / w[mk].sum())
        rows.append(r)
    P_(pd.DataFrame(rows).round(2).to_markdown(index=False) + "\n")

    for label, mask in sets.items():
        P_(f"## {label}: change in weighted squared error vs baseline, percent, 95% game-bootstrap interval\n")
        rows = []
        for name, (yhat, syn) in models.items():
            if name == base_name:
                continue
            r = {"model": name}
            for k, m in enumerate(metrics):
                pt, lo, hi = boot_pct(game_id[mask], w[mask], Y[mask, k] - yhat[mask, k], Y[mask, k] - base[mask, k], a.reps)
                r[m] = f"{pt:+.2f} [{lo:+.2f}, {hi:+.2f}]{' *' if hi < 0 or lo > 0 else ''}"
            rows.append(r)
        P_(pd.DataFrame(rows).to_markdown(index=False) + "\n")
    P_("`*` marks an interval that excludes zero. Negative is better.\n")

    P_("## Offence lineups aggregated over at least 200 test possessions: RMSE in natural units\n")
    key = pd.Series(data["OFF"].numpy()[is_test]).astype(str) + "|" + pd.Series(data["season"].numpy()[is_test]).astype(str)
    rows = []
    for name, (yhat, syn) in models.items():
        r = {"model": name}
        g = pd.DataFrame({"k": key.to_numpy(), "w": w[is_test]})
        for k, m in enumerate(metrics):
            g["y"] = w[is_test] * Y[is_test, k]; g["p"] = w[is_test] * yhat[is_test, k]
            agg = g.groupby("k")[["w", "y", "p"]].sum(); agg = agg[agg.w >= 200]
            r[m] = np.sqrt((agg.w * ((agg.y - agg.p) / agg.w * sd[k]) ** 2).sum() / agg.w.sum())
        r["lineups"] = len(agg)
        rows.append(r)
    P_(pd.DataFrame(rows).round(2).to_markdown(index=False) + "\n")

    P_("## Learned interaction term: possession-weighted s.d. in natural units (all rows) and share of prediction variance\n")
    rows = []
    for name, (yhat, syn) in models.items():
        if syn is None:
            continue
        r = {"model": name}
        for k, m in enumerate(metrics):
            vs = (w * (syn[:, k] - np.average(syn[:, k], weights=w)) ** 2).sum() / w.sum()
            vp = (w * (yhat[:, k] - np.average(yhat[:, k], weights=w)) ** 2).sum() / w.sum()
            r[m] = f"{np.sqrt(vs) * sd[k]:.2f} ({vs / vp:.1%})"
        rows.append(r)
    P_(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    if planted is not None:
        S = planted.numpy().astype(np.float64)
        P_("## Recovery of the planted interaction on test rows: weighted correlation (learned s.d. / planted s.d., standardised units)\n")
        rows = []
        for name, (yhat, syn) in models.items():
            if syn is None:
                continue
            r = {"model": name}
            for k, m in enumerate(metrics):
                a_, b_ = syn[is_test, k], S[is_test, k]; ww = w[is_test]
                ca, cb = a_ - np.average(a_, weights=ww), b_ - np.average(b_, weights=ww)
                corr = (ww * ca * cb).sum() / np.sqrt((ww * ca ** 2).sum() * (ww * cb ** 2).sum() + 1e-12)
                r[m] = f"{corr:.3f} ({np.sqrt((ww * ca ** 2).sum() / ww.sum()):.3f} / {np.sqrt((ww * cb ** 2).sum() / ww.sum()):.3f})"
            rows.append(r)
        P_(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    txt = "\n".join(L)
    with open(os.path.join(cfg["_root"], "reports", a.out), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
