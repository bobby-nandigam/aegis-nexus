"""AEGIS Nexus — M3 temporal-graph intelligence & cross-merchant discovery.

Engines 2 & 3 (AI_RESEARCH.md): discover genuinely *shared* incidents across
independent merchants from a temporal co-anomaly graph, while rejecting
coincidental co-anomalies, using pseudonymous per-merchant behavioural signals
only (never the hidden routing ids). The learned graph representation is a
compact message-passing GNN (ADR 0002: plain PyTorch, CPU, no PyTorch-Geometric).

Ablation #2 removes the graph learning; cross-merchant discovery must then
degrade. No fabricated metrics — every number comes from a recorded run.
"""
from __future__ import annotations

from . import _bootstrap  # noqa: F401  (side effect: makes aegis_repr importable)

__all__ = ["__version__"]
__version__ = "0.3.0"  # M3
