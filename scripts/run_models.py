"""Run the full model suite from the milestone and write reports/model_results*.md.

    python scripts/run_models.py [--quick] [--seeds 0 1 2] [--skip-synthetic]

Order: semi-synthetic targets -> lineup-indicator ridge -> factorization machine -> DeepSets ->
ED-HNN / AllSet / HypergraphConv (depth x width grid on the validation set, best config re-run
with several seeds) -> evaluation against RAPM on the real target and on the planted targets.
Every step is a module CLI, so any step can be re-run alone.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "src")
RES = os.path.join(ROOT, "data", "results")


def run(module: str, *args: str) -> None:
    cmd = [sys.executable, "-W", "ignore", "-m", f"synergy.{module}", *args]
    print(">>", " ".join(cmd[3:]), flush=True)
    subprocess.run(cmd, cwd=SRC, check=True)


def metric(name: str, key: str = "best_val") -> float:
    with open(os.path.join(RES, f"metrics_{name}.json"), encoding="utf-8") as f:
        return json.load(f)[key]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="one config per encoder, one seed")
    ap.add_argument("--seeds", nargs="*", type=int, default=[0, 1, 2])
    ap.add_argument("--skip-synthetic", action="store_true")
    ap.add_argument("--encoders", nargs="*", default=["deepsets", "edhnn", "allset", "hgconv"])
    a = ap.parse_args()
    os.makedirs(RES, exist_ok=True)
    if not os.path.exists(os.path.join(ROOT, "data", "processed", "hypergraph.pt")):
        run("hypergraph")

    # --- baselines without node features ---
    run("lineup_ridge")
    for k in ([8] if a.quick else [4, 8, 16]):
        run("train", "--model", "fm", "--k", str(k), "--quiet", "--name", f"fm_k{k}")
    best_k = min(([8] if a.quick else [4, 8, 16]), key=lambda k: metric(f"fm_k{k}"))

    # --- feature-based encoders: grid on validation, then seeds ---
    grid = [(1, 64, 0.2)] if a.quick else [(1, 32, 0.2), (1, 64, 0.2), (2, 64, 0.2), (2, 128, 0.2), (3, 64, 0.2), (2, 64, 0.0)]
    best_cfg = {}
    for enc in a.encoders:
        cfgs = [(0, 64, 0.2), (0, 128, 0.2)] if enc == "deepsets" and not a.quick else ([(0, 64, 0.2)] if enc == "deepsets" else grid)
        for depth, width, drop in cfgs:
            name = f"{enc}_d{depth}_w{width}_p{drop}_s0"
            if not os.path.exists(os.path.join(RES, f"metrics_{name}.json")):
                run("train", "--model", enc, "--depth", str(depth), "--width", str(width), "--dropout", str(drop), "--seed", "0", "--quiet")
        best_cfg[enc] = min(cfgs, key=lambda c: metric(f"{enc}_d{c[0]}_w{c[1]}_p{c[2]}_s0"))
        for seed in a.seeds[1:]:
            d, w, p = best_cfg[enc]
            name = f"{enc}_d{d}_w{w}_p{p}_s{seed}"
            if not os.path.exists(os.path.join(RES, f"metrics_{name}.json")):
                run("train", "--model", enc, "--depth", str(d), "--width", str(w), "--dropout", str(p), "--seed", str(seed), "--quiet")
    with open(os.path.join(RES, "best_configs.json"), "w", encoding="utf-8") as f:
        json.dump({"fm_k": best_k, **{k: list(v) for k, v in best_cfg.items()}}, f, indent=1)
    print("best configs:", best_cfg, "fm k", best_k)

    # --- evaluation on the real target ---
    run("evaluate", "--out", "model_results.md")

    # --- semi-synthetic: planted synergy of 3 and 1 points per 100 ---
    if not a.skip_synthetic:
        run("synthetic")
        for scale in ("3", "1"):
            tgt = f"data/results/synthetic.parquet:y_syn_{scale}"
            run("lineup_ridge", "--target", tgt)
            run("train", "--model", "fm", "--k", str(best_k), "--quiet", "--target", tgt, "--name", f"fm_k{best_k}")
            for enc in a.encoders:
                d, w, p = best_cfg[enc]
                run("train", "--model", enc, "--depth", str(d), "--width", str(w), "--dropout", str(p), "--seed", "0", "--quiet", "--target", tgt)
            run("evaluate", "--target", tgt, "--planted", f"s_planted_{scale}", "--out", f"model_results_synthetic_{scale}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
