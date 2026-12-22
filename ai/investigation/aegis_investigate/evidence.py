"""Read-only evidence tools — the investigator's only way to look at an incident.

Each tool returns an EvidenceItem: a name, a numeric value, and a human-readable
citation. Conclusions are grounded by citing the items that produced them. Tools
operate on M2 anomaly signatures and the M3 co-anomaly graph — pseudonymous
signals only, never routing ids.
"""
from __future__ import annotations

from dataclasses import dataclass

import networkx as nx
import numpy as np

from aegis_graph.anomaly import AnomNode
from aegis_graph.graph import GraphData, build_merchant_graph

from .signature import build_nodes, effect_magnitudes


@dataclass(slots=True)
class EvidenceItem:
    name: str
    value: float
    citation: str


@dataclass(slots=True)
class IncidentContext:
    nodes: list[AnomNode]
    graph: GraphData
    total_merchants: int


def build_context(case, cfg) -> IncidentContext:
    nodes = build_nodes(case, cfg)
    graph = build_merchant_graph(nodes, cfg.graph)
    total = len({n.merchant for n in nodes}) or cfg.corpus.merchants
    return IncidentContext(nodes=nodes, graph=graph, total_merchants=total)


def _anomalous(ctx) -> list[AnomNode]:
    return [n for n in ctx.nodes if n.anomalous]


def ev_breadth(ctx: IncidentContext) -> EvidenceItem:
    anom = {n.merchant for n in _anomalous(ctx)}
    frac = len(anom) / max(1, ctx.total_merchants)
    return EvidenceItem("breadth", frac,
                        f"{len(anom)}/{ctx.total_merchants} merchants anomalous ({frac:.2f})")


def ev_community(ctx: IncidentContext) -> EvidenceItem:
    g = ctx.graph.nxg
    n = len(ctx.graph.merchants)
    largest = max((len(c) for c in nx.connected_components(g)), default=0) if n else 0
    frac = largest / max(1, n)
    return EvidenceItem("community", float(largest),
                        f"largest signature-coherent community = {largest} merchants "
                        f"({frac:.2f} of {n} anomalous)")


def ev_signature_agreement(ctx: IncidentContext) -> EvidenceItem:
    X = ctx.graph.X
    if X.shape[0] < 2:
        return EvidenceItem("agreement", 0.0, "fewer than 2 anomalous merchants; no agreement")
    norms = np.linalg.norm(X, axis=1, keepdims=True)
    Xn = X / np.maximum(norms, 1e-12)
    S = Xn @ Xn.T
    iu = np.triu_indices(S.shape[0], k=1)
    mean_cos = float(np.clip(S[iu].mean(), -1, 1))
    return EvidenceItem("agreement", mean_cos,
                        f"mean pairwise signature cosine = {mean_cos:.2f} across anomalous merchants")


def ev_dominant_effect(ctx: IncidentContext) -> EvidenceItem:
    anom = _anomalous(ctx)
    if not anom:
        return EvidenceItem("dominant_effect", -1.0, "no anomalous merchants")
    totals = {"latency": 0.0, "failrate": 0.0, "webhook": 0.0}
    for n in anom:
        for k, v in effect_magnitudes(n.shift).items():
            totals[k] += v
    best = max(totals, key=totals.get)
    code = {"latency": 0.0, "failrate": 1.0, "webhook": 2.0}[best]
    detail = ", ".join(f"{k}={v / len(anom):.2f}" for k, v in totals.items())
    return EvidenceItem("dominant_effect", code,
                        f"dominant shift = {best} (mean effect magnitudes: {detail})")


def ev_onset_synchrony(ctx: IncidentContext) -> EvidenceItem:
    first: dict[str, int] = {}
    for n in _anomalous(ctx):
        if n.merchant not in first or n.window_idx < first[n.merchant]:
            first[n.merchant] = n.window_idx
    if len(first) < 2:
        return EvidenceItem("onset_sync", 0.0, "fewer than 2 anomalous merchants; onset trivially synced")
    std = float(np.std(list(first.values())))
    return EvidenceItem("onset_sync", std,
                        f"onset-window std = {std:.2f} across anomalous merchants (low = synchronized)")


ALL_TOOLS = {
    "breadth": ev_breadth,
    "community": ev_community,
    "agreement": ev_signature_agreement,
    "dominant_effect": ev_dominant_effect,
    "onset_sync": ev_onset_synchrony,
}
