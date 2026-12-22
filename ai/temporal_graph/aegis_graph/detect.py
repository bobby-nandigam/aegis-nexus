"""Cross-merchant shared-incident detection — four systems, one detection rule.

All systems reduce to a merchant-affinity matrix S over the anomalous merchants;
detection then declares a shared incident when a connected component of
{pairs with S ≥ τ} reaches `min_community`. The per-system edge threshold τ is
calibrated once on the TRAIN cases (a model hyperparameter) and applied to TEST.

  * local       — merchant-local: pure co-anomaly co-occurrence (no signatures,
                  no structure). The honest "it's just many anomalies" baseline.
  * correlation — non-graph: Pearson correlation of per-merchant anomaly-score
                  time series (Baseline, never weakened).
  * graph_raw   — co-anomaly graph weighted by signature similarity. This is the
                  ablation-#2 system: the graph WITHOUT learned representation.
  * graph_gnn   — co-anomaly edges reweighted by DGI-GNN embedding similarity
                  (full Engine 2+3).

Ablation #2 delta = graph_gnn − graph_raw.
"""
from __future__ import annotations

import networkx as nx
import numpy as np

from .anomaly import AnomNode
from .graph import GraphData

SYSTEMS = ("local", "correlation", "graph_raw", "graph_gnn")
LEARNED_SYSTEM = "graph_gnn"
ABLATED_SYSTEM = "graph_raw"


def _coanomaly_and_scores(nodes: list[AnomNode], merchants: list[str]):
    idx = {m: i for i, m in enumerate(merchants)}
    n = len(merchants)
    W = 1 + max((nd.window_idx for nd in nodes), default=0)
    scores = np.zeros((n, W))
    per_window: dict[int, list[int]] = {}
    for nd in nodes:
        if nd.merchant not in idx:
            continue
        i = idx[nd.merchant]
        scores[i, nd.window_idx] = nd.score
        if nd.anomalous:
            per_window.setdefault(nd.window_idx, []).append(i)
    C = np.zeros((n, n))
    for members in per_window.values():
        for a in range(len(members)):
            for b in range(a + 1, len(members)):
                C[members[a], members[b]] = C[members[b], members[a]] = 1.0
    return C, scores


def _correlation(scores: np.ndarray) -> np.ndarray:
    n = scores.shape[0]
    if scores.shape[1] < 2:
        return np.zeros((n, n))
    sd = scores.std(axis=1)
    ok = sd > 1e-9
    S = np.zeros((n, n))
    if ok.sum() >= 2:
        corr = np.corrcoef(scores[ok])
        corr = np.nan_to_num(corr, nan=0.0)
        where = np.where(ok)[0]
        for a_i, i in enumerate(where):
            for b_i, j in enumerate(where):
                S[i, j] = corr[a_i, b_i]
    np.fill_diagonal(S, 0.0)
    return np.clip(S, 0.0, 1.0)


def _cosine_matrix(Z: np.ndarray) -> np.ndarray:
    norms = np.linalg.norm(Z, axis=1, keepdims=True)
    Zn = Z / np.maximum(norms, 1e-12)
    S = Zn @ Zn.T
    np.fill_diagonal(S, 0.0)
    return np.clip(S, 0.0, 1.0)


def affinities(nodes: list[AnomNode], gd: GraphData, Z: np.ndarray | None) -> dict[str, np.ndarray]:
    C, scores = _coanomaly_and_scores(nodes, gd.merchants)
    out = {
        "local": C.copy(),                       # 0/1 co-occurrence only
        "correlation": _correlation(scores),
        "graph_raw": gd.A.copy(),                # signature-weighted co-anomaly graph
    }
    if Z is not None and Z.shape[0] == len(gd.merchants) and Z.shape[0] > 0:
        out["graph_gnn"] = _cosine_matrix(Z) * C  # embedding sim on co-anomaly edges
    else:
        out["graph_gnn"] = np.zeros_like(C)
    return out


def detect_groups(S: np.ndarray, merchants: list[str], tau: float, min_community: int):
    """Largest connected component of {edges ≥ τ} with size ≥ min_community."""
    n = len(merchants)
    g = nx.Graph()
    g.add_nodes_from(range(n))
    for i in range(n):
        for j in range(i + 1, n):
            if S[i, j] >= tau and S[i, j] > 0:
                g.add_edge(i, j)
    best: set[int] = set()
    for comp in nx.connected_components(g):
        if len(comp) >= min_community and len(comp) > len(best):
            best = comp
    if best:
        return True, frozenset(merchants[i] for i in best)
    return False, frozenset()


def calibrate_tau(train_affinities, truths, min_community: int, grid=None) -> float:
    """Pick τ maximizing F1 of has_shared over train cases (ties → larger τ)."""
    if grid is None:
        grid = np.round(np.linspace(0.0, 0.95, 20), 3)
    best_tau, best_f1 = 0.0, -1.0
    for tau in grid:
        tp = fp = fn = 0
        for (S, merchants), truth in zip(train_affinities, truths):
            pred, _ = detect_groups(S, merchants, float(tau), min_community)
            tp += pred and truth
            fp += pred and not truth
            fn += (not pred) and truth
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        rec = tp / (tp + fn) if (tp + fn) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        if f1 >= best_f1:
            best_f1, best_tau = f1, float(tau)
    return best_tau
