"""Synthetic IncidentContexts (4-D signatures) for fast, deterministic tests."""
from __future__ import annotations

import numpy as np

import aegis_investigate  # noqa: F401  (triggers bootstrap)
from aegis_graph.anomaly import AnomNode
from aegis_graph.config import GraphConfig
from aegis_graph.graph import build_merchant_graph
from aegis_investigate.evidence import IncidentContext

# 4-D signature layout: (fail, latency, wh_delay, wh_drop).
_DIR = {"latency": [0, 4, 0, 0], "failrate": [4, 0, 0, 0], "webhook": [0, 0, 4, 0]}


def _node(m, w, shift):
    return AnomNode(merchant=m, window_idx=w, shift=np.asarray(shift, float),
                    score=5.0, anomalous=True, gt_label="x")


def systemic_ctx(effect="latency", n=10, total=50, window=3):
    base = _DIR[effect]
    nodes = [_node(f"m{i}", window, base) for i in range(n)]
    g = build_merchant_graph(nodes, GraphConfig(sim_threshold=0.3))
    return IncidentContext(nodes=nodes, graph=g, total_merchants=total)


def storm_ctx(n=9, total=50, seed=0):
    rng = np.random.default_rng(seed)
    nodes = [_node(f"m{i}", 3 + (i % 2), rng.normal(size=4) * 4.0) for i in range(n)]
    g = build_merchant_graph(nodes, GraphConfig(sim_threshold=0.3))
    return IncidentContext(nodes=nodes, graph=g, total_merchants=total)


def isolated_ctx(total=50):
    nodes = [_node("m0", 4, _DIR["failrate"])]
    g = build_merchant_graph(nodes, GraphConfig(sim_threshold=0.3))
    return IncidentContext(nodes=nodes, graph=g, total_merchants=total)
