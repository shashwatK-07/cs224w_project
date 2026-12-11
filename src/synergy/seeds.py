"""Seed-aggregated comparison against RAPM (reports/model_summary.md, "Not done": the three-seed run).

    python -m synergy.seeds                                    # best configs from best_configs.json
    python -m synergy.seeds --runs edhnn_d1_w64_p0.2 ctxonly_w64_p0.2 --target data/results/targets.parquet:y_xpts
    python -m synergy.seeds --runs edhnn_d1_w64_p0.2 --tag _ctx --baseline ctxonly_w64_p0.2   # check A, seeded

A run prefix such as `edhnn_d1_w64_p0.2` names the seeds `<prefix>_s<seed><tag>[_<target col>]` in data/results
(tag e.g. `_ctx`). The baseline is RAPM, or with --baseline the seed ensemble of another (untagged) prefix.
For every prefix the report gives
  * validation wRMSE per seed;
  * the paired difference in weighted squared error vs the baseline per seed (point estimate), its mean and s.d.
    across seeds, and how many seeds have a game-bootstrap interval that excludes zero;
  * the seed ensemble (predictions averaged over seeds): paired difference with a 95% game-bootstrap
    interval on every test set and by stint length;
  * lineups aggregated over their test possessions (at least 200), for test 1 + 2 and for the held-out
    season alone: RMSE per seed and for the ensemble, and the ensemble's paired difference vs the baseline with a
    95% interval from resampling lineups.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np
import pandas as pd

from .evaluate import bootstrap_delta, wrmse
from .io import load_config
from .rapm import fit_rapm, predict


def lineup_table(st: pd.DataFrame, yhat: np.ndarray, mask: np.ndarray, min_poss: float = 200) -> pd.DataFrame:
    """Per lineup-season: possessions n and possession-weighted sums of actual and predicted margin."""
    t = st[mask]
    rows = []
    for side, sign in (("home", 1.0), ("away", -1.0)):
        rows.append(pd.DataFrame({"lineup": t.season + "|" + t[f"{side}_players"], "n": t.n_s,
                                  "y": sign * t.y_s * t.n_s, "p": sign * yhat[t.index] * t.n_s}))
    d = pd.concat(rows).groupby("lineup").sum()
    return d[d.n >= min_poss]


def lineup_delta(tm: pd.DataFrame, tb: pd.DataFrame, reps: int = 1000, seed: int = 0):
    """Paired difference in possession-weighted squared lineup error (model - base), lineup bootstrap."""
    em = (tm.y - tm.p) / tm.n
    eb = (tb.y - tb.p) / tb.n
    W, D = tm.n.to_numpy(), (tm.n * (em ** 2 - eb ** 2)).to_numpy()
    point = D.sum() / W.sum()
    rng = np.random.default_rng(seed)
    counts = rng.multinomial(len(W), np.full(len(W), 1 / len(W)), size=reps)
    deltas = (counts @ D) / (counts @ W)
    lo, hi = np.percentile(deltas, [2.5, 97.5])
    return point, lo, hi


def lineup_rmse(t: pd.DataFrame) -> float:
    return float(np.sqrt((t.n * ((t.y - t.p) / t.n) ** 2).sum() / t.n.sum()))


def fmt(pt, lo, hi):
    return f"{pt:+.2f} [{lo:+.2f}, {hi:+.2f}]{' *' if hi < 0 or lo > 0 else ''}"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", nargs="*", default=None, help="run prefixes without _s<seed>; default: best configs")
    ap.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2])
    ap.add_argument("--target", default=None, help="file:col alternative target, as in evaluate.py")
    ap.add_argument("--reps", type=int, default=1000)
    ap.add_argument("--min_poss", type=float, default=200)
    ap.add_argument("--out", default="model_results_seeds.md")
    ap.add_argument("--tag", default="", help="run-name suffix after _s<seed>, e.g. _ctx")
    ap.add_argument("--baseline", default=None, help="run prefix whose seed ensemble replaces RAPM as the baseline")
    a = ap.parse_args(argv)
    cfg = load_config()
    res_dir = os.path.join(cfg["_root"], "data", "results")
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet")).reset_index(drop=True)
    suffix = ""
    if a.target:
        f, col = a.target.split(":")
        st["y_s"] = pd.read_parquet(f if os.path.isabs(f) else os.path.join(cfg["_root"], f))[col].to_numpy()
        suffix = "_" + col
    tsuffix = a.tag + suffix
    if a.runs is None:
        with open(os.path.join(res_dir, "best_configs.json"), encoding="utf-8") as fh:
            best = json.load(fh)
        a.runs = [f"{enc}_d{c[0]}_w{c[1]}_p{c[2]}" for enc, c in best.items() if enc != "fm_k"]

    y, n = st.y_s.to_numpy(), st.n_s.to_numpy()
    tr = st.split == "train"
    rapm = predict(fit_rapm(st[tr], 2000.0), st)
    B = "RAPM"
    if a.baseline:
        bp = [os.path.join(res_dir, f"preds_{a.baseline}_s{s}{suffix}.parquet") for s in a.seeds]
        bp = [q for q in bp if os.path.exists(q)]
        if not bp:
            sys.exit(f"no predictions for baseline {a.baseline}")
        rapm = np.mean([pd.read_parquet(q).sort_values("row").y_hat.to_numpy() for q in bp], axis=0)
        B = f"{a.baseline} ({len(bp)}-seed ensemble)"
    is_test = st.split.isin(["test_games", "test_season"])
    sets = {"test 1 (games)": st.split == "test_games", "test 2 (season)": st.split == "test_season",
            "test 3 (unseen)": is_test & st.any_unseen,
            "test 1+2, no garbage, n_s > 2": is_test & (st.garbage_time == 0) & (st.n_s > 2)}
    sets = {k: v.to_numpy() for k, v in sets.items()}
    bins = {"n_s <= 2": st.n_s <= 2, "2 < n_s <= 5": (st.n_s > 2) & (st.n_s <= 5), "n_s > 5": st.n_s > 5}
    bins = {k: (v & is_test).to_numpy() for k, v in bins.items()}
    lineup_sets = {"test 1+2": is_test.to_numpy(), "test 2 (held-out season)": (st.split == "test_season").to_numpy()}
    gid = st.game_id.to_numpy()

    def delta(yhat, mk, reps):
        return bootstrap_delta(gid[mk], n[mk], y[mk] - yhat[mk], y[mk] - rapm[mk], reps)

    runs = {}
    for prefix in a.runs:
        preds = {}
        for s in a.seeds:
            p = os.path.join(res_dir, f"preds_{prefix}_s{s}{tsuffix}.parquet")
            if os.path.exists(p):
                preds[s] = pd.read_parquet(p).sort_values("row")
        if preds:
            runs[prefix + a.tag] = preds
        else:
            print(f"no predictions for {prefix}{tsuffix}", file=sys.stderr)

    L = []
    P = L.append
    P(f"# Seed-aggregated results{' (target ' + a.target + ')' if a.target else ''}\n")
    P(f"Seeds requested: {a.seeds}. Baseline: **{B if a.baseline else 'RAPM (lambda 2000) fitted on the training stints'}**. "
      f"Differences are in possession-weighted squared error, squared points per 100 possessions; negative = better "
      f"than {B}; `*` marks a 95% interval that excludes zero.\n")

    P("## Validation wRMSE per seed\n")
    rows = []
    for prefix, preds in runs.items():
        r = {"run": prefix}
        val = (st.split == "val").to_numpy()
        for s, d in preds.items():
            r[f"seed {s}"] = round(wrmse(y[val], d.y_hat.to_numpy()[val], n[val]), 3)
        rows.append(r)
    rows.append({"run": B, **{f"seed {s}": round(wrmse(y[val], rapm[val], n[val]), 3) for s in a.seeds}})
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    P(f"## Per seed: paired difference vs {B} (point estimates), mean +- s.d. over seeds, seeds significant\n")
    P("Each cell: the seeds' point estimates; their mean +- s.d.; how many seeds are significantly better than the baseline.\n")
    rows = []
    for prefix, preds in runs.items():
        r = {"run": prefix, "seeds": len(preds)}
        for label, mk in sets.items():
            res = [delta(d.y_hat.to_numpy(), mk, a.reps) for d in preds.values()]
            pts = np.array([x[0] for x in res])
            sig = sum(1 for x in res if x[2] < 0)
            r[label] = (" / ".join(f"{v:+.2f}" for v in pts) +
                        f"; mean {pts.mean():+.2f} +- {pts.std(ddof=1) if len(pts) > 1 else 0:.2f}; {sig}/{len(pts)} sig.")
        rows.append(r)
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    ens = {prefix: (np.mean([d.y_hat.to_numpy() for d in preds.values()], axis=0),
                    np.mean([d.synergy.to_numpy() for d in preds.values()], axis=0)) for prefix, preds in runs.items()}

    P(f"## Seed ensemble (predictions averaged over seeds): paired difference vs {B}, 95% game-bootstrap interval\n")
    rows = []
    for prefix, (yhat, _) in ens.items():
        rows.append({"run": prefix, **{label: fmt(*delta(yhat, mk, a.reps)) for label, mk in sets.items()}})
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    P("## Seed ensemble by stint length, test 1 + test 2 (same units)\n")
    rows = []
    for prefix, (yhat, _) in ens.items():
        rows.append({"run": prefix, **{label: fmt(*delta(yhat, mk, a.reps)) for label, mk in bins.items()}})
    P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    for label, mk in lineup_sets.items():
        base_t = lineup_table(st, rapm, mk, a.min_poss)
        P(f"## Lineups aggregated over their {label} possessions (at least {a.min_poss:g}): {len(base_t)} lineups\n")
        P("RMSE of the possession-weighted lineup margin; paired difference in weighted squared lineup error vs "
          f"{B} for the seed ensemble, 95% interval from resampling lineups.\n")
        rows = [{"run": B, "RMSE per seed": "", "ensemble RMSE": round(lineup_rmse(base_t), 3), "ensemble vs baseline": ""}]
        for prefix, preds in runs.items():
            per_seed = [lineup_rmse(lineup_table(st, d.y_hat.to_numpy(), mk, a.min_poss)) for d in preds.values()]
            et = lineup_table(st, ens[prefix][0], mk, a.min_poss)
            rows.append({"run": prefix, "RMSE per seed": " / ".join(f"{v:.3f}" for v in per_seed),
                         "ensemble RMSE": round(lineup_rmse(et), 3), "ensemble vs baseline": fmt(*lineup_delta(et, base_t, a.reps))})
        P(pd.DataFrame(rows).to_markdown(index=False) + "\n")

    txt = "\n".join(L)
    with open(os.path.join(cfg["_root"], "reports", a.out), "w", encoding="utf-8") as fh:
        fh.write(txt)
    print(txt)
    return 0


if __name__ == "__main__":
    sys.exit(main())
