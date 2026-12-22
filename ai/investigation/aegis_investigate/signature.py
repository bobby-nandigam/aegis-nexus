"""M4-local anomaly signature: a focused, interpretable 4-D behavioural shift.

M3's full-feature detector is too noisy here: the error-type fractions (computed
over a handful of failures) and other sparse rates throw frequent spurious
deviations, so nearly every merchant looks anomalous. Incidents move four stable,
aggregate dimensions — failure rate, latency, webhook delay, webhook drop — so we
score each `(merchant, window)` on just those, relative to the merchant's own
baseline. This both selects genuinely affected merchants and gives a signature on
which coherent (systemic) and diverse (coincidental) incidents actually differ.
"""
from __future__ import annotations

import numpy as np
from aegis_repr.features import FEATURE_NAMES, feature_matrix
from aegis_repr.segment import segment_run

from aegis_graph.anomaly import AnomNode
from aegis_graph.corpus import _repr_corpus

# Signature layout and the effect each dimension indicates.
SIG_DIMS = ("fail", "latency", "wh_delay", "wh_drop")
_FAIL = FEATURE_NAMES.index("fail_rate")
_LAT = FEATURE_NAMES.index("lat_mean_k")
_WHD = FEATURE_NAMES.index("wh_delay_mean_k")
_WHP = FEATURE_NAMES.index("wh_present_rate")


def effect_magnitudes(sig: np.ndarray) -> dict[str, float]:
    """Map a 4-D signature to the three systemic effect strengths."""
    return {"latency": abs(sig[1]), "failrate": abs(sig[0]),
            "webhook": max(abs(sig[2]), abs(sig[3]))}


def build_nodes(case, cfg) -> list[AnomNode]:
    segs = segment_run(case.run, _repr_corpus(cfg.corpus))
    if not segs:
        return []
    feats = feature_matrix(segs)
    # Raw 4-D signature (webhook drop = negative present-rate, so "more drop" is +).
    raw = np.column_stack([feats[:, _FAIL], feats[:, _LAT], feats[:, _WHD], -feats[:, _WHP]])

    by_merchant: dict[str, list[int]] = {}
    for i, s in enumerate(segs):
        by_merchant.setdefault(s.merchant, []).append(i)
    shift = np.zeros_like(raw)
    for idxs in by_merchant.values():
        shift[idxs] = raw[idxs] - np.median(raw[idxs], axis=0)

    z = shift / (shift.std(axis=0, ddof=0) + 1e-9)
    scores = np.max(np.abs(z), axis=1)
    thr = cfg.signature.sigma_threshold
    return [AnomNode(merchant=s.merchant, window_idx=s.window_idx, shift=z[i],
                     score=float(scores[i]), anomalous=bool(scores[i] > thr), gt_label=s.label)
            for i, s in enumerate(segs)]
