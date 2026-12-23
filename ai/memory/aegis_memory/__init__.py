"""AEGIS Nexus — M6: episodic memory & continuous learning (Engine 7).

A retrieval-augmented investigator that accumulates *verified* incident
experience over a stream and uses it to resolve cases the memoryless M4 engine
cannot. Safety is built in: unverified agent conclusions never become labels
(contamination guard), human corrections override stored labels, and the store
is versioned so a degrading update can be rolled back.

Ablation #6: remove episodic memory ⇒ the memoryless M4 investigator, whose
accuracy does not improve with experience.
"""
from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.6.0"
