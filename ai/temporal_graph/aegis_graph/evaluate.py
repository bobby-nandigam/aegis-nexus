"""M3 metrics (Engine 3): does the system find genuinely shared incidents and
reject coincidental ones?

Per system, over the TEST cases:
  * precision / recall / f1 of the run-level "has a shared incident" decision;
  * group_jaccard — on correctly-flagged shared cases, overlap of the recovered
    merchant group with ground truth;
  * false_correlation_rate — fraction of coincidental STORM cases wrongly flagged
    shared (the key honesty metric).
Across seeds we report mean ± t-based 95% CI; "insufficient" (None) when a metric
has no supporting cases.
"""
from __future__ import annotations

from typing import Optional

import numpy as np
from scipy import stats

METRICS = ("precision", "recall", "f1", "group_jaccard", "false_correlation_rate")


def _jaccard(a: frozenset, b: frozenset) -> float:
    if not a and not b:
        return 1.0
    u = len(a | b)
    return len(a & b) / u if u else 0.0


def evaluate_system(preds, truths) -> dict:
    """preds/truths: parallel lists of (has_shared, group, case_type)."""
    tp = fp = fn = 0
    jac, adv_total, adv_flagged = [], 0, 0
    for (p_has, p_grp, _ptype), (t_has, t_grp, ttype) in zip(preds, truths):
        tp += p_has and t_has
        fp += p_has and not t_has
        fn += (not p_has) and t_has
        if t_has and p_has:
            jac.append(_jaccard(p_grp, t_grp))
        if ttype == "storm":
            adv_total += 1
            adv_flagged += bool(p_has)
    prec = tp / (tp + fp) if (tp + fp) else None
    rec = tp / (tp + fn) if (tp + fn) else None
    f1 = (2 * prec * rec / (prec + rec)) if (prec and rec) else (0.0 if (prec is not None and rec is not None) else None)
    return {
        "precision": prec, "recall": rec, "f1": f1,
        "group_jaccard": float(np.mean(jac)) if jac else None,
        "false_correlation_rate": (adv_flagged / adv_total) if adv_total else None,
        "counts": {"tp": tp, "fp": fp, "fn": fn, "adv_total": adv_total, "adv_flagged": adv_flagged},
    }


def _ci(values, confidence: float) -> dict:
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


def aggregate(per_seed: list[dict], confidence: float) -> dict:
    return {m: _ci([d.get(m) for d in per_seed], confidence) for m in METRICS}
