"""AEGIS Nexus — M2 payment-behaviour representation learning.

Engine 1 (AI_RESEARCH.md): learn embeddings of payment event sequences that
capture behavioural similarity *without* failure labels, and that generalize to
unseen incident families. A classical baseline is compared head-to-head, and the
AI-removal ablation (#1) removes the learned representation and must collapse to
that baseline.

Nothing in this package fabricates metrics: every number reported comes from a
run recorded in MODEL_EVALUATION.md / ABLATION_STUDY.md.
"""
from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.2.0"  # M2
