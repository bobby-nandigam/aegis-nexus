"""Shared statistics: t-based confidence intervals and multi-seed aggregation
(identical convention to M2–M4)."""
from __future__ import annotations

import numpy as np
from scipy import stats


def ci(values, confidence: float) -> dict:
    vals = [v for v in values if v is not None]
    if not vals:
        return {"mean": None, "ci_low": None, "ci_high": None, "n": 0, "values": values}
    arr = np.array(vals, dtype=float)
    mean = float(arr.mean())
    if arr.size < 2:
        return {"mean": mean, "ci_low": None, "ci_high": None, "n": arr.size, "values": values}
    sem = stats.sem(arr)
    half = float(sem * stats.t.ppf(0.5 + confidence / 2, arr.size - 1)) if sem > 0 else 0.0
    return {"mean": mean, "ci_low": mean - half, "ci_high": mean + half, "n": arr.size, "values": values}


def aggregate(per_seed, metrics, confidence: float) -> dict:
    return {m: ci([d.get(m) for d in per_seed], confidence) for m in metrics}


def ablation(per_seed, full, ablated, metrics, confidence: float) -> dict:
    out = {}
    for m in metrics:
        deltas = []
        for ps in per_seed:
            a, b = ps[full].get(m), ps[ablated].get(m)
            deltas.append(None if (a is None or b is None) else a - b)
        out[m] = ci(deltas, confidence)
    return out
