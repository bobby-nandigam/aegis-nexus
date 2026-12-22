"""Compact message-passing GNN, trained unsupervised with Deep Graph Infomax.

A 2-layer GCN encoder (plain PyTorch, CPU — no PyTorch-Geometric, per ADR 0002)
maps each merchant's shift-signature node features to an embedding by passing
messages along the temporal co-anomaly graph. It is trained with DGI (Veličković
et al. 2019): maximize agreement between node embeddings and a graph summary on
the real graph versus a feature-corrupted one. No labels are used.

The point of the learning, tested by ablation #2: message passing should make
merchants in a genuine shared incident converge to coherent embeddings (many
mutually-reinforcing neighbours) while a coincidental 2-merchant overlap does
not — structure the raw signature graph alone may not separate.
"""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn


def normalize_adj(A: np.ndarray) -> torch.Tensor:
    """Symmetric-normalized adjacency with self-loops: D^-1/2 (A+I) D^-1/2."""
    n = A.shape[0]
    Ah = A + np.eye(n)
    d = Ah.sum(axis=1)
    dinv = np.where(d > 0, d ** -0.5, 0.0)
    Ahat = (dinv[:, None] * Ah) * dinv[None, :]
    return torch.tensor(Ahat, dtype=torch.float32)


class GCNEncoder(nn.Module):
    def __init__(self, in_dim: int, hidden: int, layers: int, dropout: float):
        super().__init__()
        dims = [in_dim] + [hidden] * layers
        self.ws = nn.ModuleList(nn.Linear(dims[i], dims[i + 1]) for i in range(layers))
        self.dropout = dropout

    def forward(self, X: torch.Tensor, Ahat: torch.Tensor) -> torch.Tensor:
        h = X
        for i, w in enumerate(self.ws):
            h = Ahat @ w(h)
            if i < len(self.ws) - 1:
                h = torch.relu(h)
                h = torch.dropout(h, self.dropout, self.training)
        return h


class DGI(nn.Module):
    def __init__(self, in_dim: int, hidden: int, layers: int, dropout: float):
        super().__init__()
        self.encoder = GCNEncoder(in_dim, hidden, layers, dropout)
        self.disc = nn.Bilinear(hidden, hidden, 1)

    def readout(self, Z: torch.Tensor) -> torch.Tensor:
        return torch.sigmoid(Z.mean(dim=0))

    def forward(self, X, Ahat, gen: torch.Generator):
        Z = self.encoder(X, Ahat)                      # real
        s = self.readout(Z)
        perm = torch.randperm(X.size(0), generator=gen)
        Zc = self.encoder(X[perm], Ahat)               # corrupted (feature shuffle)
        sexp = s.unsqueeze(0).expand(Z.size(0), -1)
        pos = self.disc(Z, sexp).squeeze(-1)
        neg = self.disc(Zc, sexp).squeeze(-1)
        return pos, neg

    @torch.no_grad()
    def embed(self, X, Ahat) -> np.ndarray:
        self.eval()
        return self.encoder(X, Ahat).cpu().numpy().astype(np.float64)


def train_dgi(graphs, in_dim: int, cfg, seed: int) -> DGI:
    """Train one DGI across all training graphs (inductive over cases).

    graphs: list of (X_tensor, Ahat_tensor) with ≥2 nodes.
    """
    torch.manual_seed(seed)
    model = DGI(in_dim, cfg.hidden, cfg.layers, cfg.dropout)
    graphs = [g for g in graphs if g[0].size(0) >= 2]
    if not graphs:
        return model
    opt = torch.optim.Adam(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    bce = nn.BCEWithLogitsLoss()
    gen = torch.Generator(); gen.manual_seed(seed + 1)
    model.train()
    for _ in range(cfg.epochs):
        order = torch.randperm(len(graphs), generator=gen).tolist()
        for gi in order:
            X, Ahat = graphs[gi]
            pos, neg = model(X, Ahat, gen)
            loss = bce(pos, torch.ones_like(pos)) + bce(neg, torch.zeros_like(neg))
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model
