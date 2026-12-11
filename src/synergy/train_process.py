"""Train one process model (per-100 offensive profile of a lineup against a defence) and save predictions.

    python -m synergy.train_process --model edhnn --depth 1 --width 64 --dropout 0.2 --seed 0 [--context] [--no_lineup]
    python -m synergy.train_process --model deepsets --depth 0 --target data/results/synthetic_process.pt:0.1

Targets are the K standardised process metrics in process.pt. Loss: mean over metrics of the
possession-weighted squared error + lam * (sum o^2 + sum d^2) / sum w. Offence/defence coefficients
start at the ridge solution (penalty per metric chosen on validation); the interaction head starts
at zero. Early stopping on the validation score sqrt(mean_k weighted MSE_k).
Writes data/results/preds_proc_<name>.parquet with y_hat_<k>, syn_<k>, ctx_<k> (standardised units).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import torch

from .io import load_config
from .models import ProcessModel
from .process import fit_process_ridge

SPLITS = ["train", "val", "test_games", "test_season"]
LAMS = [500.0, 2000.0, 8000.0]


def load_data(cfg: dict, target: str | None):
    out = cfg["processed_dir"]
    data = torch.load(os.path.join(out, "process.pt"), weights_only=False)
    hg = torch.load(os.path.join(out, "hypergraph.pt"), weights_only=False)
    for k in ("X", "node_idx", "edge_idx", "num_edges", "players"):
        data[k] = hg[k]
    planted = None
    if target:
        f, tag = target.split(":")
        syn = torch.load(f if os.path.isabs(f) else os.path.join(cfg["_root"], f), weights_only=False)
        data["Y"] = syn[f"Y_syn_{tag}"]
        planted = syn[f"S_{tag}"]
    return data, planted


def score(model, data, idx):
    model.eval()
    with torch.no_grad():
        yhat, _, _ = model(data, idx)
    w = data["w"][idx, None]
    return float(torch.sqrt(((w * (data["Y"][idx] - yhat) ** 2).sum(0) / w.sum()).mean()))


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="edhnn", choices=["edhnn", "allset", "hgconv", "deepsets"])
    ap.add_argument("--depth", type=int, default=1)
    ap.add_argument("--width", type=int, default=64)
    ap.add_argument("--dropout", type=float, default=0.2)
    ap.add_argument("--lam", type=float, default=None, help="ridge penalty on o, d (default: the per-metric value chosen for the init, averaged)")
    ap.add_argument("--wd", type=float, default=1e-4)
    ap.add_argument("--lr", type=float, default=5e-3)
    ap.add_argument("--lr_add", type=float, default=1e-3, help="learning rate for o, d, mu, h")
    ap.add_argument("--epochs", type=int, default=300)
    ap.add_argument("--patience", type=int, default=30)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--context", action="store_true")
    ap.add_argument("--no_lineup", action="store_true")
    ap.add_argument("--target", default=None, help="file.pt:tag with a planted process synergy")
    ap.add_argument("--name", default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    cfg = load_config()
    data, _ = load_data(cfg, a.target)
    P, K = len(data["players"]), data["Y"].size(1)
    split = data["split"].numpy()
    theta0, lams, _ = fit_process_ridge(data, P, split == 0, LAMS, select=split == 1)
    lam = a.lam if a.lam is not None else float(np.exp(np.log(lams).mean()))
    if a.no_lineup:
        name = a.name or f"ctxonly_w{a.width}_p{a.dropout}_s{a.seed}"
    else:
        name = a.name or f"{a.model}_d{a.depth}_w{a.width}_p{a.dropout}_s{a.seed}"
        if a.context:
            name += "_ctx"
    if a.target:
        name += "_syn" + a.target.split(":")[1]
    model = ProcessModel(a.model, data["X"].size(1), a.width, a.depth, a.dropout, P, K, theta0,
                         ctx_dim=data["ctx"].size(1) if a.context else 0, lineup=not a.no_lineup)
    groups = [{"params": model.head_parameters(), "lr": a.lr, "weight_decay": a.wd}] if model.head_parameters() else []
    groups.append({"params": [model.o, model.d, model.mu, model.h], "lr": a.lr_add, "weight_decay": 0.0})
    opt = torch.optim.Adam(groups)
    idx = {s: torch.nonzero(data["split"] == i).squeeze(1) for i, s in enumerate(SPLITS)}
    Y, w = data["Y"], data["w"]
    w_train = w[idx["train"]].sum()

    best, best_state, bad, hist = np.inf, None, 0, []
    val0 = score(model, data, idx["val"])
    t0 = time.time()
    for epoch in range(1, a.epochs + 1):
        model.train()
        opt.zero_grad()
        b = idx["train"]
        yhat, _, _ = model(data, b)
        loss = ((w[b, None] * (Y[b] - yhat) ** 2).sum(0) / w[b].sum()).mean() + lam * (model.o.pow(2).sum() + model.d.pow(2).sum()) / w_train
        loss.backward()
        opt.step()
        val = score(model, data, idx["val"])
        hist.append(val)
        if val < best - 1e-5:
            best, bad = val, 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
        if not a.quiet and (epoch % 10 == 0 or epoch == 1):
            print(f"epoch {epoch:4d}  train {score(model, data, idx['train']):.4f}  val {val:.4f}  best {best:.4f}  {time.time() - t0:.0f}s", flush=True)
        if bad >= a.patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    rows = []
    with torch.no_grad():
        for s in SPLITS:
            yhat, syn, ctx = model(data, idx[s])
            df = pd.DataFrame({"row": idx[s].numpy(), "split": s})
            for k, m in enumerate(data["metrics"]):
                df[f"y_hat_{m}"] = yhat[:, k].numpy(); df[f"syn_{m}"] = syn[:, k].numpy(); df[f"ctx_{m}"] = ctx[:, k].numpy()
            rows.append(df)
    preds = pd.concat(rows).sort_values("row").reset_index(drop=True)
    out = os.path.join(cfg["_root"], "data", "results")
    preds.to_parquet(os.path.join(out, f"preds_proc_{name}.parquet"), index=False)
    metrics = {"name": name, "args": vars(a), "ridge_lams": lams.tolist(), "lam": lam, "val_ridge_init": val0, "best_val": best,
               "epochs": len(hist), "best_epoch": int(np.argmin(hist)) + 1, "seconds": time.time() - t0,
               **{f"score_{s}": score(model, data, idx[s]) for s in SPLITS}}
    with open(os.path.join(out, f"metrics_proc_{name}.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    print(json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in metrics.items() if k != "args"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
