"""Temporal co-anomaly graph over merchants.

Nodes are merchants that are anomalous in at least one window. An edge joins two
merchants only when they are anomalous *in the same window* (temporal
co-occurrence) with *similar* behavioural-shift signatures (cosine ≥ threshold);
the edge weight is that similarity. This is where the hidden structure lives: a
shared incident makes many merchants co-anomalous with a coherent signature even
when they route through different processors, whereas a coincidental overlap
produces at most a weak, small clique.

The graph is built only from pseudonymous per-merchant shift signatures — never
from the routing ids that actually caused the incident.
"""
from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np

from .anomaly import AnomNode
from .config import GraphConfig


@dataclass(slots=True)
class GraphData:
    merchants: list[str]
    X: np.ndarray            # (n, F) node features = mean anomalous shift signature
    A: np.ndarray            # (n, n) symmetric weighted adjacency (zero diagonal)
    nxg: nx.Graph


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    na, nb = np.linalg.norm(a), np.linalg.norm(b)
    if na < 1e-12 or nb < 1e-12:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def build_merchant_graph(nodes: list[AnomNode], gcfg: GraphConfig) -> GraphData:
    anoms = [n for n in nodes if n.anomalous]
    merchants = sorted({n.merchant for n in anoms})
    idx = {m: i for i, m in enumerate(merchants)}
    n = len(merchants)
    F = nodes[0].shift.shape[0] if nodes else 0

    # Node feature = mean of a merchant's anomalous shift signatures.
    acc = np.zeros((n, F)); cnt = np.zeros(n)
    per_window: dict[int, list[AnomNode]] = {}
    for a in anoms:
        i = idx[a.merchant]
        acc[i] += a.shift; cnt[i] += 1
        per_window.setdefault(a.window_idx, []).append(a)
    X = acc / np.maximum(cnt, 1)[:, None]

    A = np.zeros((n, n))
    for group in per_window.values():
        for p in range(len(group)):
            for q in range(p + 1, len(group)):
                a, b = group[p], group[q]
                s = _cosine(a.shift, b.shift)
                if s >= gcfg.sim_threshold:
                    i, j = idx[a.merchant], idx[b.merchant]
                    A[i, j] = A[j, i] = max(A[i, j], s)

    nxg = nx.Graph()
    nxg.add_nodes_from(range(n))
    for i in range(n):
        for j in range(i + 1, n):
            if A[i, j] > 0:
                nxg.add_edge(i, j, weight=A[i, j])
    return GraphData(merchants=merchants, X=X, A=A, nxg=nxg)
