"""AEGIS Nexus — M4 autonomous investigation (Engine 4).

A typed, iterative, evidence-gathering investigator: given an incident (with M2
anomaly + M3 graph context), it forms competing root-cause hypotheses, gathers
read-only evidence, revises on contradiction, calibrates confidence, and says
"insufficient evidence" when warranted. Grounded in real evidence — every
conclusion cites the evidence that supports it; no fabricated certainty.

The reasoner is pluggable (reasoner.Reasoner): the structured, offline,
deterministic reasoner is implemented now; an LLM reasoner can be dropped behind
the same interface later and whichever performs best chosen in production.
Ablation #3 removes the hypothesis engine, leaving no autonomous investigation.
"""
from __future__ import annotations

from . import _bootstrap  # noqa: F401  (side effect: import paths for M2/M3/sim)

__all__ = ["__version__"]
__version__ = "0.4.0"  # M4
