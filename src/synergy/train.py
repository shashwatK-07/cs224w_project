"""Train one model on the hypergraph and save its predictions on every split.

    python -m synergy.train --model edhnn --depth 2 --width 64 --dropout 0.2 --seed 0
    python -m synergy.train --model fm --k 8
    python -m synergy.train --model edhnn --target data/results/synthetic.parquet:y_syn_3
    python -m synergy.train --model edhnn --context             # + head on period / clock / margin
    python -m synergy.train --no_lineup --context              # RAPM + context only, no lineup term
    python -m synergy.train --model edhnn --min_poss 3 --no_garbage   # fit on n_s >= 3, non-garbage stints

Loss: possession-weighted squared error + lam * sum(beta^2) / sum(n_s)  (milestone Listing 4).
beta and h start at the RAPM solution fitted on the training stints with the same lam; the last
layer of g starts at zero, so epoch 0 is exactly RAPM. Early stopping on validation weighted RMSE.
Writes data/results/preds_<name>.parquet (y_hat, synergy per stint) and metrics_<name>.json.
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
from .models import FMModel, SynergyModel
from .rapm import fit_rapm

SPLITS = ["train", "val", "test_games", "test_season"]


def wrmse(y, yhat, w):
    return float(torch.sqrt((w * (y - yhat) ** 2).sum() / w.sum()))


def fit_mask(st, min_poss, no_garbage):
    """Stints eligible for fitting (training and validation) under the stint filter."""
    m = st.n_s >= min_poss
    if no_garbage:
        m &= st.garbage_time == 0
    return m.to_numpy()


def rapm_init(cfg, data, lam, target, keep=None):
    st = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet")).reset_index(drop=True)
    if target is not None:
        st["y_s"] = target
    tr = (st.split == "train").to_numpy()
    if keep is not None:
        tr &= keep
    m = fit_rapm(st[tr], lam)
    beta = np.zeros(len(data["players"]), dtype=np.float32)
    for p, i in m["player_ix"].items():
        beta[np.searchsorted(data["players"], p)] = m["beta"][i]
    return beta, float(m["h"])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="edhnn", choices=["edhnn", "allset", "hgconv", "deepsets", "fm"])
    ap.add_argument("--depth", type=int, default=2)
    ap.add_argument("--width", type=int, default=64)
    ap.add_argument("--dropout", type=float, default=0.2)
    ap.add_argument("--k", type=int, default=8, help="FM factor dimension")
    ap.add_argument("--fm_init", type=float, default=0.1, help="FM factor initial scale")
    ap.add_argument("--fm_lr", type=float, default=2e-2, help="FM factor learning rate")
    ap.add_argument("--lam", type=float, default=2000.0, help="ridge penalty on beta")
    ap.add_argument("--wd", type=float, default=1e-4, help="weight decay on encoder/decoder")
    ap.add_argument("--lr", type=float, default=5e-3)
    ap.add_argument("--lr_rapm", type=float, default=1e-3, help="learning rate for beta and h")
    ap.add_argument("--epochs", type=int, default=300)
    ap.add_argument("--patience", type=int, default=30)
    ap.add_argument("--batch", type=int, default=0, help="stints per step; 0 = full batch")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--target", default=None, help="file:column with an alternative target (semi-synthetic)")
    ap.add_argument("--context", action="store_true", help="add a head on stint-situation features (period, clock, margin)")
    ap.add_argument("--no_lineup", action="store_true", help="drop the encoder and synergy term (RAPM + context only)")
    ap.add_argument("--min_poss", type=float, default=0.0, help="fit only on stints with n_s >= this")
    ap.add_argument("--no_garbage", action="store_true", help="fit only on non-garbage-time stints")
    ap.add_argument("--orders", nargs="*", type=int, default=[], help="sub-lineup orders with their own synergy head, e.g. 2 3 5")
    ap.add_argument("--edge_id", action="store_true", help="one penalised scalar per sub-lineup edge of the given orders (identity-based)")
    ap.add_argument("--lam_edge", type=float, default=2000.0, help="ridge penalty on the edge scalars")
    ap.add_argument("--name", default=None)
    ap.add_argument("--quiet", action="store_true")
    a = ap.parse_args(argv)
    torch.manual_seed(a.seed); np.random.seed(a.seed)
    cfg = load_config()
    data = torch.load(os.path.join(cfg["processed_dir"], "hypergraph.pt"), weights_only=False)
    target = None
    if a.target:
        f, col = a.target.split(":")
        target = pd.read_parquet(f if os.path.isabs(f) else os.path.join(cfg["_root"], f))[col].to_numpy(np.float32)
        data["y"] = torch.tensor(target)
    if a.no_lineup:
        name = a.name or f"ctxonly_w{a.width}_p{a.dropout}_s{a.seed}"
    else:
        name = a.name or (f"{a.model}_d{a.depth}_w{a.width}_p{a.dropout}_s{a.seed}" if a.model != "fm" else f"fm_k{a.k}_s{a.seed}")
        if a.context:
            name += "_ctx"
        if a.orders:
            name += "_o" + "".join(str(k) for k in a.orders)
        if a.edge_id:
            name += "_id"
    if a.min_poss > 0:
        name += f"_n{a.min_poss:g}"
    if a.no_garbage:
        name += "_ng"
    if a.target:
        name += "_" + a.target.split(":")[1]

    st_cols = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints_model.parquet"), columns=["n_s", "garbage_time"])
    keep = fit_mask(st_cols, a.min_poss, a.no_garbage) if (a.min_poss > 0 or a.no_garbage) else None
    beta0, h0 = rapm_init(cfg, data, a.lam, target, keep)
    if a.model == "fm" and not a.no_lineup:
        model = FMModel(len(data["players"]), a.k, beta0, h0, init_scale=a.fm_init)
        groups = [{"params": [model.v], "lr": a.fm_lr, "weight_decay": a.wd}]
    else:
        model = SynergyModel(a.model, data["X"].size(1), a.width, a.depth, a.dropout, len(data["players"]), beta0, h0,
                             ctx_dim=data["ctx"].size(1) if a.context else 0, lineup=not a.no_lineup,
                             orders=tuple(a.orders), edge_id=a.edge_id, num_edges_mo=int(data.get("num_edges_mo", 0)))
        groups = [{"params": model.head_parameters(), "lr": a.lr, "weight_decay": a.wd}] if model.head_parameters() else []
        if a.edge_id:
            groups.append({"params": [model.gamma], "lr": a.lr_rapm, "weight_decay": 0.0})
    groups.append({"params": [model.beta, model.h], "lr": a.lr_rapm, "weight_decay": 0.0})
    opt = torch.optim.Adam(groups)
    idx = {s: torch.nonzero(data["split"] == i).squeeze(1) for i, s in enumerate(SPLITS)}
    if keep is not None:   # fit and select on the filtered stints; predictions are still saved for every stint
        k = torch.tensor(keep)
        for s in ("train", "val"):
            idx[s] = idx[s][k[idx[s]]]
    y, n = data["y"], data["n"]
    n_train = n[idx["train"]].sum()

    def evaluate(split):
        model.eval()
        with torch.no_grad():
            yhat, _, _ = model(data, idx[split])
        return wrmse(y[idx[split]], yhat, n[idx[split]])

    best, best_state, bad, hist = np.inf, None, 0, []
    val0 = evaluate("val")
    t0 = time.time()
    for epoch in range(1, a.epochs + 1):
        model.train()
        perm = idx["train"][torch.randperm(len(idx["train"]))]
        batches = [perm] if a.batch <= 0 else perm.split(a.batch)
        for b in batches:
            opt.zero_grad()
            yhat, _, _ = model(data, b)
            loss = (n[b] * (y[b] - yhat) ** 2).sum() / n[b].sum() + a.lam * model.beta.pow(2).sum() / n_train
            if a.edge_id:
                loss = loss + a.lam_edge * model.gamma.pow(2).sum() / n_train
            loss.backward()
            opt.step()
        val = evaluate("val")
        hist.append(val)
        if val < best - 1e-4:
            best, bad = val, 0
            best_state = {k: v.detach().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
        if not a.quiet and (epoch % 10 == 0 or epoch == 1):
            print(f"epoch {epoch:4d}  train wRMSE {evaluate('train'):.3f}  val {val:.3f}  best {best:.3f}  {time.time() - t0:.0f}s", flush=True)
        if bad >= a.patience:
            break
    model.load_state_dict(best_state)
    model.eval()
    rows = []
    full_idx = {s: torch.nonzero(data["split"] == i).squeeze(1) for i, s in enumerate(SPLITS)}
    with torch.no_grad():
        for s in SPLITS:
            yhat, syn, ctx = model(data, full_idx[s])
            rows.append(pd.DataFrame({"row": full_idx[s].numpy(), "split": s, "y_hat": yhat.numpy(),
                                      "synergy": syn.numpy(), "context": ctx.numpy()}))
    preds = pd.concat(rows).sort_values("row").reset_index(drop=True)
    out = os.path.join(cfg["_root"], "data", "results")
    os.makedirs(out, exist_ok=True)
    preds.to_parquet(os.path.join(out, f"preds_{name}.parquet"), index=False)
    metrics = {"name": name, "args": vars(a), "val_rapm_init": val0, "best_val": best, "epochs": len(hist),
               "fit_stints": int(len(idx["train"])),
               "best_epoch": int(np.argmin(hist)) + 1, "seconds": time.time() - t0,
               **{f"wrmse_{s}": evaluate(s) for s in SPLITS}, "h": model.h.item(), "beta_sd": model.beta.detach().std().item()}
    with open(os.path.join(out, f"metrics_{name}.json"), "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=1)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in metrics.items() if k != "args"}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
