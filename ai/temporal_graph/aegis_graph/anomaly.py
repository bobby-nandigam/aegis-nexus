"""Per-(merchant, window) behavioural-shift signatures — the pseudonymous signal.

For each merchant we take its M2 behavioural features per window, subtract the
merchant's own across-window baseline (median), and standardize. The resulting
*shift* vector says HOW that merchant's behaviour changed, without any incident
label and without any routing id — so everything downstream (graph, GNN,
detection) operates on privacy-preserving per-merchant signals, per AI_RESEARCH
Engine 3. A window is "anomalous" when its shift magnitude is in the top tail.

This stage is deliberately merchant-local: on its own it can say "merchant m
changed in window w" but nothing about whether merchants SHARE a cause. That is
the job of the cross-merchant graph.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from aegis_repr.features import feature_matrix
from aegis_repr.segment import segment_run

from .config import AnomalyConfig, CorpusConfig
from .corpus import Case, _repr_corpus


@dataclass(slots=True)
class AnomNode:
    merchant: str
    window_idx: int
    shift: np.ndarray      # standardized behavioural-shift signature
    score: float           # shift magnitude (anomaly strength)
    anomalous: bool
    gt_label: str          # ground-truth incident kind or "normal" (EVAL ONLY)


def anomaly_table(case: Case, cfg: CorpusConfig, acfg: AnomalyConfig) -> list[AnomNode]:
    segs = segment_run(case.run, _repr_corpus(cfg))
    if not segs:
        return []
    feats = feature_matrix(segs)  # (n, F)

    # Per-merchant baseline (median over that merchant's windows) → shift.
    by_merchant: dict[str, list[int]] = {}
    for i, s in enumerate(segs):
        by_merchant.setdefault(s.merchant, []).append(i)
    shift = np.zeros_like(feats)
    for idxs in by_merchant.values():
        base = np.median(feats[idxs], axis=0)
        shift[idxs] = feats[idxs] - base

    # Standardize each feature's shift by its global scale (unit variance).
    scale = shift.std(axis=0, ddof=0) + 1e-9
    shift_z = shift / scale

    scores = np.linalg.norm(shift_z, axis=1)
    thr = float(np.percentile(scores, acfg.anomaly_percentile))
    nodes = []
    for i, s in enumerate(segs):
        nodes.append(AnomNode(
            merchant=s.merchant, window_idx=s.window_idx, shift=shift_z[i],
            score=float(scores[i]), anomalous=bool(scores[i] > thr), gt_label=s.label,
        ))
    return nodes
