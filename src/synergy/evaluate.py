"""Compare every saved model against RAPM (milestone Sec. 6, "How we will measure it").

    python -m synergy.evaluate [--include edhnn allset ...] [--target file:col --planted col] [--out model_results.md]

For each preds_*.parquet in data/results:
  * possession-weighted RMSE per split;
  * the paired difference in possession-weighted squared error vs RAPM with a 95% interval from
    resampling whole games (1000 replicates), on test 1, test 2 and test 3 (unseen lineups);
  * the same by stint length;
  * error on lineups aggregated over all their test possessions (at least 200);
  * the share of prediction variance due to the synergy term, per season;
  * for semi-synthetic runs, the possession-weighted correlation between the learned synergy
    term and the planted one on test stints.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys

import numpy as np
import pandas as pd

from .io import load_config
from .rapm import fit_rapm, predict


def bootstrap_delta(game_id, n, e_model, e_rapm, reps=1000, seed=0):
    """Paired difference in weighted MSE (model - rapm) with a game-level bootstrap interval."""
    df = pd.DataFrame({"g": game_id, "w": n, "dm": n * e_model ** 2, "dr": n * e_rapm ** 2})
    per = df.groupby("g")[["w", "dm", "dr"]].sum()
    W, DM, DR = per.w.to_numpy(), per.dm.to_numpy(), per.dr.to_numpy()
    point = (DM.sum() - DR.sum()) / W.sum()
    rng = np.random.default_rng(seed)
    G = len(per)
    counts = rng.multinomial(G, np.full(G, 1 / G), size=reps)
    deltas = (counts @ (DM - DR)) / (counts @ W)
    lo, hi = np.percentile(deltas, [2.5, 97.5])
    return point, lo, hi


def wrmse(y, yhat, w):
    return float(np.sqrt((w * (y - yhat) ** 2).sum() / w.sum()))


def aggregated_lineup_error(st, yhat, min_poss=200):
    """RMSE over lineups of the possession-weighted actual vs predicted margin, test stints only."""
    t = st[st.split.isin(["test_games", "test_season"])]
    rows = []
    for side, sign in (("home", 1.0), ("away", -1.0)):
        rows.append(pd.DataFrame({"lineup": t.season + "|" + t[f"{side}_players"], "n": t.n_s,
                                  "y": sign * t.y_s * t.n_s, "p": sign * yhat[t.index] * t.n_s}))
    d = pd.concat(rows).groupby("lineup").sum()
    d = d[d.n >= min_poss]
    if len(d) == 0:
        return float("nan"), 0
    return float(np.sqrt((d.n * (d.y / d.n - d.p / d.n) ** 2).sum() / d.n.sum())), len(d)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--include", nargs="*", default=None, help="substrings of run names to include")
    ap.add_argument("--exclude", nargs="*", default=["tune"])
    ap.add_argument("--target", default=None, help="file:col alternative target (semi-synthetic)")
    ap.add_argument("--planted", default=None, help="column of the planted synergy in the target file")
    ap.add_argument("--out", default="model_results.md")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--baseline", default=None, help="run name to compare against instead of RAPM (e.g. ctxonly_w64_p0.2_s0)")
    ap.add_argument("--train_min_poss", type=float, default=0.0, help="fit the RAPM baseline on stints with n_s >= this")
    ap.add_argument("--train_no_garbage", action="store_true", help="fit the RAPM baseline on non-garbage stints only")
    a = ap.parse_args(argv)
    cfg = load_config()
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet")).reset_index(drop=True)
    planted = None
    if a.target:
        f, col = a.target.split(":")
        tf = pd.read_parquet(f if os.path.isabs(f) else os.path.join(cfg["_root"], f))
        st["y_s"] = tf[col].to_numpy()
        if a.planted:
            planted = tf[a.planted].to_numpy()
    res_dir = os.path.join(cfg["_root"], "data", "results")
    y, n = st.y_s.to_numpy(), st.n_s.to_numpy()
    tr = st.split == "train"
    fit_label = ""
    if a.train_min_poss > 0:
        tr &= st.n_s >= a.train_min_poss
        fit_label += f", fit on n_s >= {a.train_min_poss:g}"
    if a.train_no_garbage:
        tr &= st.garbage_time == 0
        fit_label += ", non-garbage"
    m = fit_rapm(st[tr], 2000.0)
    rapm = predict(m, st)
    mean = float((st[tr].y_s * st[tr].n_s).sum() / st[tr].n_s.sum())
    rapm_name = f"RAPM (lam 2000{fit_label})"
    models = {"intercept only": (np.full(len(st), mean), None), rapm_name: (rapm, None)}
    for p in sorted(glob.glob(os.path.join(res_dir, "preds_*.parquet"))):
        name = os.path.basename(p)[6:-8]
        if name.startswith("proc_"):          # process-model predictions (evaluate_process.py)
            continue
        if a.include and not any(s in name for s in a.include):
            continue
        if any(s in name for s in a.exclude):
            continue
        if a.target and not name.endswith(col):
            continue
        if not a.target and "_y_" in name:    # runs on an alternative target (y_syn_*, y_xpts)
            continue
        d = pd.read_parquet(p).sort_values("row")
        models[name] = (d.y_hat.to_numpy(), d.synergy.to_numpy())
    base_name = rapm_name
    if a.baseline:
        if a.baseline not in models:
            d = pd.read_parquet(os.path.join(res_dir, f"preds_{a.baseline}.parquet")).sort_values("row")
            models[a.baseline] = (d.y_hat.to_numpy(), d.synergy.to_numpy())
        base_name = a.baseline
    base = models[base_name][0]

    is_test = st.split.isin(["test_games", "test_season"])
    sets = {"test 1 (games)": st.split == "test_games", "test 2 (season)": st.split == "test_season",
            "test 3 (unseen)": is_test & st.any_unseen,
            "test 1+2, no garbage time, n_s > 2": is_test & (st.garbage_time == 0) & (st.n_s > 2)}
    L = []
    P = L.append
    P(f"# Model results{' (target ' + a.target + ')' if a.target else ''}\n")
    if a.baseline or fit_label:
        P(f"Paired differences are against **{base_name}**.\n")
    P("## Possession-weighted RMSE (points per 100 possessions)\n")
    rows = []
    for name, (yhat, syn) in models.items():
        r = {"model": name}
        for s in ["val", "test_games", "test_season"]:
            mask = (st.split == s).to_numpy()
            r[s] = wrmse(y[mask], yhat[mask], n[mask])
        mask = sets["test 3 (unseen)"].to_numpy()
        r["test 3 (unseen)"] = wrmse(y[mask], yhat[mask], n[mask])
        rows.append(r)
    P(pd.DataFrame(rows).round(3).to_markdown(index=False) + "\n")

    P(f"## Paired difference in weighted squared error vs {'RAPM' if base_name == rapm_name else base_name} (negative = better), 95% game-bootstrap interval\n")
    rows = []
    for name, (yhat, syn) in models.items():
        if name == base_name:
            continue
        r = {"model": name}
        for label, mask in sets.items():
            mk = mask.to_numpy()
            pt, lo, hi = bootstrap_delta(st.game_id[mk].to_numpy(), n[mk], y[mk] - yhat[mk], y[mk] - base[mk], a.reps)
            r[label] = f"{pt:+.2f} [{lo:+.2f}, {hi:+.2f}]{' *' if hi < 0 or lo > 0 else ''}"
        rows.append(r)
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")
    P("`*` marks an interval that excludes zero. Units: squared points per 100 possessions.\n")

    P(f"## By stint length, test 1 + test 2 (difference vs {'RAPM' if base_name == rapm_name else base_name}, same units)\n")
    bins = {"n_s <= 2": st.n_s <= 2, "2 < n_s <= 5": (st.n_s > 2) & (st.n_s <= 5), "n_s > 5": st.n_s > 5}
    test = st.split.isin(["test_games", "test_season"])
    rows = []
    for name, (yhat, syn) in models.items():
        if name == base_name:
            continue
        r = {"model": name}
        for label, mask in bins.items():
            mk = (mask & test).to_numpy()
            pt, lo, hi = bootstrap_delta(st.game_id[mk].to_numpy(), n[mk], y[mk] - yhat[mk], y[mk] - base[mk], a.reps)
            r[label] = f"{pt:+.2f} [{lo:+.2f}, {hi:+.2f}]"
        rows.append(r)
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    P("## Lineups aggregated over all their test possessions (at least 200)\n")
    rows = []
    for name, (yhat, syn) in models.items():
        e, k = aggregated_lineup_error(st, yhat)
        rows.append({"model": name, "aggregated RMSE": e, "lineups": k})
    P(pd.DataFrame(rows).round(3).to_markdown(index=False) + "\n")

    P("## Share of prediction variance due to the synergy term, by season (all stints)\n")
    rows = []
    for name, (yhat, syn) in models.items():
        if syn is None:
            continue
        r = {"model": name}
        for season in sorted(st.season.unique()):
            mk = (st.season == season).to_numpy()
            w = n[mk]
            vs = (w * (syn[mk] - np.average(syn[mk], weights=w)) ** 2).sum() / w.sum()
            vp = (w * (yhat[mk] - np.average(yhat[mk], weights=w)) ** 2).sum() / w.sum()
            r[season] = f"{vs / vp:.1%} (sd {np.sqrt(vs):.2f})"
        rows.append(r)
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    if planted is not None:
        P("## Recovery of the planted synergy (test stints)\n")
        rows = []
        mk = test.to_numpy()
        w = n[mk]
        for name, (yhat, syn) in models.items():
            if syn is None:
                continue
            a_, b_ = syn[mk], planted[mk]
            ca, cb = a_ - np.average(a_, weights=w), b_ - np.average(b_, weights=w)
            corr = (w * ca * cb).sum() / np.sqrt((w * ca ** 2).sum() * (w * cb ** 2).sum())
            rows.append({"model": name, "weighted corr(learned, planted)": corr,
                         "learned sd": np.sqrt((w * ca ** 2).sum() / w.sum()), "planted sd": np.sqrt((w * cb ** 2).sum() / w.sum()),
                         "RMSE of synergy term": np.sqrt((w * (a_ - b_) ** 2).sum() / w.sum())})
        P(pd.DataFrame(rows).round(3).to_markdown(index=False) + "\n")

    txt = "\n".join(L)
    with open(os.path.join(cfg["_root"], "reports", a.out), "w", encoding="utf-8") as f:
        f.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
