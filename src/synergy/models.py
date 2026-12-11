"""Encoders and the antisymmetric decoder (milestone Sec. 5, Listing 4).

Every encoder maps node features X to lineup embeddings z_e. The decoder adds an antisymmetric
synergy term to RAPM:  y_hat = h*home + sum_A beta - sum_B beta + g(z_A, z_B) - g(z_B, z_A).
  * deepsets : z_e = rho(sum_u phi(x_u)) with no message passing (depth 0 of any encoder)
  * edhnn    : ED-HNN layers (Wang et al. 2023): m_e = sum phi(x_u); x_v' = psi(x_v, sum_e rho(x_v, m_e))
  * allset   : AllDeepSets layers (Chien et al. 2022): V->E and E->V multiset functions
  * hgconv   : PyG HypergraphConv (Fey & Lenssen 2019)
  * fm       : factorization machine with pairwise teammate terms (no node features)
"""
from __future__ import annotations

import torch
import torch.nn as nn
import torch.nn.functional as F


def mlp(d_in: int, d_out: int, hidden: int | None = None, dropout: float = 0.0) -> nn.Sequential:
    hidden = hidden or d_out
    return nn.Sequential(nn.Linear(d_in, hidden), nn.ReLU(), nn.Dropout(dropout), nn.Linear(hidden, d_out))


def scatter_sum(src: torch.Tensor, index: torch.Tensor, size: int) -> torch.Tensor:
    return torch.zeros(size, src.size(1), dtype=src.dtype, device=src.device).index_add_(0, index, src)


class EDHNNLayer(nn.Module):
    def __init__(self, d: int, dropout: float):
        super().__init__()
        self.phi = mlp(d, d, dropout=dropout)          # player -> message to lineup
        self.rho = mlp(2 * d, d, dropout=dropout)      # (player, lineup summary) -> message to player
        self.psi = mlp(2 * d, d, dropout=dropout)      # (player, aggregated messages) -> new player state
        self.norm = nn.LayerNorm(d)

    def forward(self, x, node_idx, edge_idx, num_edges):
        m = scatter_sum(self.phi(x)[node_idx], edge_idx, num_edges)
        msg = self.rho(torch.cat([x[node_idx], m[edge_idx]], dim=-1))
        agg = scatter_sum(msg, node_idx, x.size(0))
        return self.norm(x + self.psi(torch.cat([x, agg], dim=-1)))


class AllSetLayer(nn.Module):
    """AllDeepSets: f_V->E(S) = MLP(sum MLP(x_u)),  f_E->V(S) = MLP(sum MLP(m_e))."""

    def __init__(self, d: int, dropout: float):
        super().__init__()
        self.v2e_in, self.v2e_out = mlp(d, d, dropout=dropout), mlp(d, d, dropout=dropout)
        self.e2v_in, self.e2v_out = mlp(d, d, dropout=dropout), mlp(d, d, dropout=dropout)
        self.norm = nn.LayerNorm(d)

    def forward(self, x, node_idx, edge_idx, num_edges):
        m = self.v2e_out(scatter_sum(self.v2e_in(x)[node_idx], edge_idx, num_edges))
        agg = self.e2v_out(scatter_sum(self.e2v_in(m)[edge_idx], node_idx, x.size(0)))
        return self.norm(x + agg)


class HGConvLayer(nn.Module):
    def __init__(self, d: int, dropout: float):
        super().__init__()
        from torch_geometric.nn import HypergraphConv
        self.conv = HypergraphConv(d, d)
        self.dropout = dropout
        self.norm = nn.LayerNorm(d)

    def forward(self, x, node_idx, edge_idx, num_edges):
        hyperedge_index = torch.stack([node_idx, edge_idx])
        h = F.relu(self.conv(x, hyperedge_index))
        return self.norm(x + F.dropout(h, self.dropout, self.training))


LAYERS = {"edhnn": EDHNNLayer, "allset": AllSetLayer, "hgconv": HGConvLayer}


class Encoder(nn.Module):
    def __init__(self, kind: str, d_in: int, d: int, depth: int, dropout: float):
        super().__init__()
        self.inp = nn.Sequential(nn.Linear(d_in, d), nn.ReLU(), nn.Dropout(dropout))
        layer = LAYERS["edhnn" if kind == "deepsets" else kind]
        self.layers = nn.ModuleList([layer(d, dropout) for _ in range(0 if kind == "deepsets" else depth)])
        self.pool_in = mlp(d, d, dropout=dropout)
        self.pool_out = mlp(d, d, dropout=dropout)

    def forward(self, X, node_idx, edge_idx, num_edges):
        x = self.inp(X)
        for layer in self.layers:
            x = layer(x, node_idx, edge_idx, num_edges)
        z = self.pool_out(scatter_sum(self.pool_in(x)[node_idx], edge_idx, num_edges))   # lineup embedding
        return x, z


class SynergyModel(nn.Module):
    """RAPM plus an antisymmetric synergy term over lineup embeddings.

    ctx_dim > 0 adds a separate head c(ctx) on stint-situation features (period, clock, margin), so
    situation is modelled explicitly and the lineup term has to add something beyond it.
    lineup=False drops the encoder and synergy term altogether (RAPM + context only).
    Returns (prediction, synergy term, context term).
    """

    def __init__(self, kind: str, d_in: int, d: int, depth: int, dropout: float, num_players: int,
                 beta0=None, h0: float = 0.0, ctx_dim: int = 0, lineup: bool = True,
                 orders: tuple[int, ...] = (), edge_id: bool = False, num_edges_mo: int = 0):
        super().__init__()
        self.lineup = lineup
        self.orders = tuple(orders)          # sub-lineup orders with their own synergy head (2, 3, 5)
        self.edge_id = edge_id               # also learn one penalised scalar per pair/trio/lineup edge
        if lineup:
            self.encoder = Encoder(kind, d_in, d, depth, dropout)
            self.g = mlp(2 * d, 1, hidden=d, dropout=dropout)
            nn.init.zeros_(self.g[-1].weight); nn.init.zeros_(self.g[-1].bias)   # start exactly at RAPM
            self.g_order = nn.ModuleDict()
            for k in self.orders:
                m = mlp(d, 1, hidden=d, dropout=dropout)
                nn.init.zeros_(m[-1].weight); nn.init.zeros_(m[-1].bias)
                self.g_order[str(k)] = m
        if edge_id:
            self.gamma = nn.Parameter(torch.zeros(num_edges_mo))
        self.c = None
        if ctx_dim > 0:
            self.c = mlp(ctx_dim, 1, hidden=d, dropout=dropout)
            nn.init.zeros_(self.c[-1].weight); nn.init.zeros_(self.c[-1].bias)
        self.beta = nn.Parameter(torch.zeros(num_players) if beta0 is None else torch.as_tensor(beta0, dtype=torch.float32).clone())
        self.h = nn.Parameter(torch.tensor(float(h0)))

    def head_parameters(self):
        ps = list(self.c.parameters()) if self.c is not None else []
        if self.lineup:
            ps += list(self.encoder.parameters()) + list(self.g.parameters()) + list(self.g_order.parameters())
        return ps

    def rapm(self, PA, PB, home):
        return self.h * home + self.beta[PA].sum(1) - self.beta[PB].sum(1)

    def sub_edges(self, data, idx, k, side):
        """Edge ids of the order-k sub-lineups of side A or B for the given stints: (n, 10) or (n, 1)."""
        if k == 5:
            return data[side][idx].unsqueeze(1)
        return data[f"{side}{k}"][idx]

    def forward(self, data, idx):
        out = self.rapm(data["PA"][idx], data["PB"][idx], data["home"][idx])
        synergy = torch.zeros_like(out)
        multi = bool(self.orders) or self.edge_id
        if self.lineup:
            if multi:
                _, z = self.encoder(data["X"], data["node_idx_mo"], data["edge_idx_mo"], data["num_edges_mo"])
            else:
                _, z = self.encoder(data["X"], data["node_idx"], data["edge_idx"], data["num_edges"])
            zA, zB = z[data["A"][idx]], z[data["B"][idx]]
            synergy = (self.g(torch.cat([zA, zB], -1)) - self.g(torch.cat([zB, zA], -1))).squeeze(-1)
            for k in self.orders:                # own-lineup synergy composed from order-k sub-lineups
                s_k = self.g_order[str(k)](z).squeeze(-1)      # one scalar per edge, computed once
                synergy = synergy + s_k[self.sub_edges(data, idx, k, "A")].sum(1) - s_k[self.sub_edges(data, idx, k, "B")].sum(1)
        if self.edge_id:
            for k in (self.orders or (5,)):
                synergy = synergy + self.gamma[self.sub_edges(data, idx, k, "A")].sum(1) - self.gamma[self.sub_edges(data, idx, k, "B")].sum(1)
        context = self.c(data["ctx"][idx]).squeeze(-1) if self.c is not None else torch.zeros_like(out)
        return out + synergy + context, synergy, context


class FMModel(nn.Module):
    """Factorization machine: RAPM plus pairwise teammate terms sum_{i<j in A} <v_i, v_j> (minus the same for B)."""

    def __init__(self, num_players: int, k: int, beta0=None, h0: float = 0.0, init_scale: float = 0.01):
        super().__init__()
        self.v = nn.Parameter(init_scale * torch.randn(num_players, k))
        self.beta = nn.Parameter(torch.zeros(num_players) if beta0 is None else torch.as_tensor(beta0, dtype=torch.float32).clone())
        self.h = nn.Parameter(torch.tensor(float(h0)))

    def pair(self, P):
        v = self.v[P]                                   # (n, 5, k)
        return 0.5 * ((v.sum(1) ** 2).sum(-1) - (v ** 2).sum(-1).sum(-1))

    def rapm(self, PA, PB, home):
        return self.h * home + self.beta[PA].sum(1) - self.beta[PB].sum(1)

    def forward(self, data, idx):
        PA, PB = data["PA"][idx], data["PB"][idx]
        synergy = self.pair(PA) - self.pair(PB)
        return self.rapm(PA, PB, data["home"][idx]) + synergy, synergy, torch.zeros_like(synergy)


class ProcessModel(nn.Module):
    """Offence/defence additive model per process metric plus a lineup interaction term.

    For a row with offence lineup O (players P_O) and defence lineup D (players P_D):
        y_k = mu_k + h_k * off_home + sum_{i in P_O} o_{ik} + sum_{j in P_D} d_{jk} + g_k(z_O, z_D) [+ c_k(ctx)]
    o, d, mu, h start at the ridge solution (theta0, shape (2P+2, K)); g and c start at zero.
    Returns (prediction, interaction term, context term), each (n, K) in standardised units.
    """

    def __init__(self, kind: str, d_in: int, d: int, depth: int, dropout: float, num_players: int, K: int,
                 theta0=None, ctx_dim: int = 0, lineup: bool = True):
        super().__init__()
        P = num_players
        self.lineup = lineup
        if theta0 is None:
            theta0 = torch.zeros(2 * P + 2, K)
        theta0 = torch.as_tensor(theta0, dtype=torch.float32)
        self.o = nn.Parameter(theta0[:P].clone())
        self.d = nn.Parameter(theta0[P:2 * P].clone())
        self.mu = nn.Parameter(theta0[2 * P].clone())
        self.h = nn.Parameter(theta0[2 * P + 1].clone())
        if lineup:
            self.encoder = Encoder(kind, d_in, d, depth, dropout)
            self.g = mlp(2 * d, K, hidden=d, dropout=dropout)
            nn.init.zeros_(self.g[-1].weight); nn.init.zeros_(self.g[-1].bias)
        self.c = None
        if ctx_dim > 0:
            self.c = mlp(ctx_dim, K, hidden=d, dropout=dropout)
            nn.init.zeros_(self.c[-1].weight); nn.init.zeros_(self.c[-1].bias)

    def head_parameters(self):
        ps = list(self.c.parameters()) if self.c is not None else []
        if self.lineup:
            ps += list(self.encoder.parameters()) + list(self.g.parameters())
        return ps

    def additive(self, data, idx):
        return (self.mu + self.h * data["off_home"][idx, None] + self.o[data["POFF"][idx]].sum(1)
                + self.d[data["PDEF"][idx]].sum(1))

    def forward(self, data, idx):
        out = self.additive(data, idx)
        syn = torch.zeros_like(out)
        if self.lineup:
            _, z = self.encoder(data["X"], data["node_idx"], data["edge_idx"], data["num_edges"])
            syn = self.g(torch.cat([z[data["OFF"][idx]], z[data["DEF"][idx]]], -1))
        ctx = self.c(data["ctx"][idx]) if self.c is not None else torch.zeros_like(out)
        return out + syn + ctx, syn, ctx
