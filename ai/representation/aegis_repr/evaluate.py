"""Representation-quality metrics on held-out segments.

Labels are used ONLY here, to score embeddings that were produced without them.
Two complementary views of representation quality:

  * Clustering recovery: cluster the embeddings (KMeans, k = #true labels) and
    compare to ground truth — ARI, NMI, and cluster purity.
  * Retrieval: for each segment, do its k nearest neighbours share its incident
    label? (macro precision@k.)

Across seeds we report mean ± a t-based confidence interval, never a single run.
When the held-out set is too small or single-label, metrics are reported as
"insufficient evidence" (None) rather than a fabricated number.
"""
from __future__ import annotations

import math
from typing import Optional

import numpy as np
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, normalized_mutual_info_score
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import normalize

# Clustering recovery (imbalance-robust ARI/NMI; purity for reference) plus
# label-MACRO retrieval so the dominant "normal" class cannot inflate the score,
# and an incident-only retrieval that directly asks whether same-cause segments
# group together.
METRICS = ("ari", "nmi", "purity", "precision_at_k", "incident_precision_at_k")


def _purity(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    total = 0
    for c in np.unique(y_pred):
        labels = y_true[y_pred == c]
        if labels.size:
            total += np.bincount(labels).max()
    return total / y_true.size


def _precision_at_k_by_label(X: np.ndarray, y: np.ndarray, k: int) -> dict[int, float]:
    """Mean precision@k for the peered queries of each label id."""
    counts = np.bincount(y)
    has_peer = counts[y] >= 2
    if has_peer.sum() < 2:
        return {}
    kk = min(k, X.shape[0] - 1)
    nn = NearestNeighbors(n_neighbors=kk + 1, metric="cosine").fit(X)
    _, idx = nn.kneighbors(X)
    per_label: dict[int, list[float]] = {}
    for i in np.where(has_peer)[0]:
        neigh = idx[i][1:]  # drop self
        per_label.setdefault(int(y[i]), []).append(float(np.mean(y[neigh] == y[i])))
    return {lbl: float(np.mean(v)) for lbl, v in per_label.items()}


def evaluate_embedding(X: np.ndarray, labels: list[str], k: int, seed: int) -> dict:
    n = X.shape[0]
    classes = sorted(set(labels))
    out = {"n": n, "n_labels": len(classes), "labels": classes}
    if n < 4 or len(classes) < 2:
        for m in METRICS:
            out[m] = None
        out["insufficient"] = True
        return out

    y = np.array([classes.index(l) for l in labels])
    Xn = normalize(X)  # cosine geometry
    km = KMeans(n_clusters=len(classes), random_state=seed, n_init=10).fit(Xn)
    yp = km.labels_
    out["ari"] = float(adjusted_rand_score(y, yp))
    out["nmi"] = float(normalized_mutual_info_score(y, yp))
    out["purity"] = float(_purity(y, yp))

    by_label = _precision_at_k_by_label(Xn, y, k)
    if by_label:
        out["precision_at_k"] = float(np.mean(list(by_label.values())))  # label-macro
        normal_idx = classes.index("normal") if "normal" in classes else -1
        inc = [v for lbl, v in by_label.items() if lbl != normal_idx]
        out["incident_precision_at_k"] = float(np.mean(inc)) if inc else None
    else:
        out["precision_at_k"] = None
        out["incident_precision_at_k"] = None
    out["precision_at_k_by_label"] = {classes[l]: v for l, v in by_label.items()}
    out["insufficient"] = False
    return out


def _ci(values: list[float], confidence: float) -> dict:
    vals = [v for v in values if v is not None]
    if not vals:
        return {"mean": None, "ci_low": None, "ci_high": None, "n": 0, "values": values}
    arr = np.array(vals, dtype=float)
    mean = float(arr.mean())
    if arr.size < 2:
        return {"mean": mean, "ci_low": None, "ci_high": None, "n": arr.size, "values": values}
    sem = stats.sem(arr)
    half = float(sem * stats.t.ppf(0.5 + confidence / 2, arr.size - 1)) if sem > 0 else 0.0
    return {"mean": mean, "ci_low": mean - half, "ci_high": mean + half,
            "n": arr.size, "values": values}


def aggregate(per_seed: list[dict], confidence: float) -> dict:
    """per_seed: list of evaluate_embedding results (one per seed) for ONE system."""
    agg = {}
    for m in METRICS:
        agg[m] = _ci([d.get(m) for d in per_seed], confidence)
    return agg
