"""Case-level retrieval keys.

The retrieval key for an incident is exactly M4's 5-D evidence vector
(breadth, community, agreement, dominant_effect, onset_sync) — the same
pseudonymous signals the investigator reasons over, so memory indexes on what
the engine actually sees. A StandardScaler fit on a held-out calibration pool
(never scored) puts the dimensions on a comparable scale for distance.
"""
from __future__ import annotations

import numpy as np
from sklearn.preprocessing import StandardScaler

from . import _bootstrap  # noqa: F401
from aegis_investigate.config import ground_truth
from aegis_investigate.evidence import build_context
from aegis_investigate.reasoner import _evidence_vector

FEATURE_NAMES = ("breadth", "community", "agreement", "dominant_effect", "onset_sync")


def case_context(case, icfg):
    return build_context(case, icfg)


def case_feature(ctx) -> np.ndarray:
    return _evidence_vector(ctx)


def label_of(case) -> str:
    return ground_truth(case)


def fit_scaler(contexts) -> StandardScaler:
    X = np.vstack([case_feature(c) for c in contexts])
    return StandardScaler().fit(X)
