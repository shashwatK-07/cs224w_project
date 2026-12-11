"""Hypergraph tensors: player-season nodes, one hyperedge per distinct lineup in a season.

    python -m synergy.hypergraph        # writes data/processed/hypergraph.pt

The hypergraph uses node features and lineup membership only (never stint margins), so it is
built over the lineups of every split without leaking labels. Each stint row references its home
and away hyperedges, its ten player (beta) indices, the home flag, possessions and target.
"""
from __future__ import annotations

import os
import sys
from itertools import combinations

import numpy as np
import pandas as pd
import torch

from .clock import period_len, period_start
from .features import FEATURES
from .io import load_config

SPLIT_IDS = {"train": 0, "val": 1, "test_games": 2, "test_season": 3}
CTX_NAMES = ["p1", "p2", "p3", "p4", "ot", "clock_frac", "at_period_start", "last_2min", "margin", "abs_margin", "game_frac"]


def stint_context(cfg: dict, st: pd.DataFrame) -> np.ndarray:
    """Situation known at the start of each stint: period, clock, score margin (home - away).

    Used only by the context checks (train.py --context / --no_lineup); the margin is taken from the
    full stint table so points scored in stints dropped from the modelling table are not lost.
    """
    full = pd.read_parquet(os.path.join(cfg["processed_dir"], "stints.parquet"))[["game_id", "stint_idx", "pts_home", "pts_away"]]
    full = full.sort_values(["game_id", "stint_idx"])
    diff = full.pts_home - full.pts_away
    full["margin_start"] = diff.groupby(full.game_id).cumsum() - diff
    m = st[["game_id", "stint_idx"]].merge(full[["game_id", "stint_idx", "margin_start"]], on=["game_id", "stint_idx"], how="left")
    margin = m.margin_start.to_numpy(np.float32)
    assert not np.isnan(margin).any()
    per = st.period_start.to_numpy()
    plen = np.array([period_len(int(q)) for q in per], dtype=np.float32)
    pst = np.array([period_start(int(q)) for q in per], dtype=np.float32)
    remaining = pst + plen - st.t_start.to_numpy(np.float32)
    ctx = np.column_stack([
        (per == 1), (per == 2), (per == 3), (per == 4), (per >= 5),
        remaining / plen,
        st.t_start.to_numpy(np.float32) == pst,
        (remaining <= 1200) & (per >= 4),
        np.clip(margin, -30, 30) / 10.0,
        np.clip(np.abs(margin), 0, 30) / 10.0,
        st.t_start.to_numpy(np.float32) / (4 * 7200.0),
    ]).astype(np.float32)
    return ctx


def build(cfg: dict) -> dict:
    out = cfg["processed_dir"]
    st = pd.read_parquet(os.path.join(out, "stints_model.parquet")).reset_index(drop=True)
    nodes = pd.read_parquet(os.path.join(out, "nodes.parquet"))
    node_of = {(int(p), s): int(i) for p, s, i in zip(nodes.pid, nodes.season, nodes.node_id)}

    # hyperedges
    lineups = pd.concat([st[["season", "home_players"]].rename(columns={"home_players": "l"}),
                         st[["season", "away_players"]].rename(columns={"away_players": "l"})]).drop_duplicates()
    lineups = lineups.sort_values(["season", "l"]).reset_index(drop=True)
    edge_of = {(s, l): i for i, (s, l) in enumerate(zip(lineups.season, lineups.l))}
    node_idx, edge_idx = [], []
    for e, (s, l) in enumerate(zip(lineups.season, lineups.l)):
        for p in l.split(","):
            node_idx.append(node_of[(int(p), s)])
            edge_idx.append(e)

    # multi-order incidence: every pair and trio of teammates that share a lineup in a season gets its
    # own hyperedge, numbered after the lineups. Lets a model learn interactions at the orders with
    # dense data (pairs share thousands of possessions) and compose them upward.
    sub_of = {2: {}, 3: {}}
    lineup_sub = {2: [], 3: []}
    for s, l in zip(lineups.season, lineups.l):
        ps = sorted(int(p) for p in l.split(","))
        for k in (2, 3):
            ids = []
            for comb in combinations(ps, k):
                ids.append(sub_of[k].setdefault((s, comb), len(sub_of[k])))
            lineup_sub[k].append(ids)
    E5, E2, E3 = len(lineups), len(sub_of[2]), len(sub_of[3])
    node_mo, edge_mo = list(node_idx), list(edge_idx)
    for k, base in ((2, E5), (3, E5 + E2)):
        for (s, comb), e in sub_of[k].items():
            for p in comb:
                node_mo.append(node_of[(p, s)]); edge_mo.append(base + e)
    lineup_pairs = np.array(lineup_sub[2]) + E5          # (E5, 10) pair edge ids per lineup
    lineup_trios = np.array(lineup_sub[3]) + E5 + E2     # (E5, 10)
    edge_order = np.concatenate([np.full(E5, 5), np.full(E2, 2), np.full(E3, 3)])

    # players (beta index, shared across seasons as in RAPM)
    players = sorted({int(p) for col in ("home_players", "away_players") for l in st[col] for p in l.split(",")})
    beta_ix = {p: i for i, p in enumerate(players)}
    A = np.array([edge_of[(s, l)] for s, l in zip(st.season, st.home_players)])
    B = np.array([edge_of[(s, l)] for s, l in zip(st.season, st.away_players)])
    PA = np.array([[beta_ix[int(p)] for p in l.split(",")] for l in st.home_players])
    PB = np.array([[beta_ix[int(p)] for p in l.split(",")] for l in st.away_players])

    X = torch.tensor(nodes[[f"z_{c}" for c in FEATURES]].to_numpy(np.float32))
    X = torch.cat([X, torch.tensor(nodes.no_prior_stats.to_numpy(np.float32))[:, None]], dim=1)
    seasons = sorted(st.season.unique())
    data = dict(
        X=X, node_idx=torch.tensor(node_idx), edge_idx=torch.tensor(edge_idx), num_edges=len(lineups),
        edge_season=torch.tensor([seasons.index(s) for s in lineups.season]),
        A=torch.tensor(A), B=torch.tensor(B), PA=torch.tensor(PA), PB=torch.tensor(PB),
        home=torch.tensor(st.home_s.to_numpy(np.float32)), n=torch.tensor(st.n_s.to_numpy(np.float32)),
        y=torch.tensor(st.y_s.to_numpy(np.float32)), split=torch.tensor(st.split.map(SPLIT_IDS).to_numpy()),
        season=torch.tensor([seasons.index(s) for s in st.season]), any_unseen=torch.tensor(st.any_unseen.to_numpy()),
        game_id=st.game_id.to_numpy(), players=np.array(players), seasons=seasons, num_nodes=len(nodes),
        ctx=torch.tensor(stint_context(cfg, st)), ctx_names=CTX_NAMES,
        garbage_time=torch.tensor(st.garbage_time.to_numpy().astype(bool)),
        node_idx_mo=torch.tensor(node_mo), edge_idx_mo=torch.tensor(edge_mo), num_edges_mo=E5 + E2 + E3,
        edge_order=torch.tensor(edge_order), num_edges_by_order={5: E5, 2: E2, 3: E3},
        A2=torch.tensor(lineup_pairs[A]), B2=torch.tensor(lineup_pairs[B]),
        A3=torch.tensor(lineup_trios[A]), B3=torch.tensor(lineup_trios[B]),
    )
    return data


def main(argv=None):
    cfg = load_config()
    d = build(cfg)
    p = os.path.join(cfg["processed_dir"], "hypergraph.pt")
    torch.save(d, p)
    print(f"nodes {d['num_nodes']}  hyperedges {d['num_edges']}  incidences {len(d['node_idx'])}  stints {len(d['y'])}  players {len(d['players'])} -> {p}")
    print(f"multi-order: {d['num_edges_by_order']} edges, {len(d['node_idx_mo'])} incidences")
    return 0


if __name__ == "__main__":
    sys.exit(main())
