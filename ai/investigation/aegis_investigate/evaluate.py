"""M4 metrics (Engine 4): is the investigation accurate, grounded, calibrated,
and does it refuse to blame a shared cause when there isn't one?

Per system, over TEST cases:
  * accuracy             — predicted root cause == ground truth (abstention counts
                           as not-correct).
  * false_conclusion_rate — on coincidental-storm cases, fraction concluding a
                           SYSTEMIC cause (blaming one cause wrongly). Abstaining
                           or answering "coincidental" is not a false conclusion.
  * grounding_rate       — fraction of non-abstained reports citing ≥1 evidence.
  * abstention_rate      — fraction answering "insufficient evidence".
  * ece                  — expected calibration error of non-abstained confidences.
Across seeds: mean ± t-based 95% CI.
"""
from __future__ import annotations

import numpy as np
from scipy import stats

from .config import INSUFFICIENT

METRICS = ("accuracy", "false_conclusion_rate", "grounding_rate", "abstention_rate", "ece")


def _ece(confs, corrects, bins: int) -> float | None:
    if not confs:
        return None
    confs = np.array(confs); corrects = np.array(corrects, dtype=float)
    edges = np.linspace(0.0, 1.0, bins + 1)
    total = len(confs); err = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (confs > lo) & (confs <= hi) if lo > 0 else (confs >= lo) & (confs <= hi)
        if m.sum():
            err += (m.sum() / total) * abs(corrects[m].mean() - confs[m].mean())
    return float(err)


def evaluate_system(preds, bins: int) -> dict:
    """preds: list of (report, gt_label, case_type)."""
    n = len(preds)
    correct = abst = grounded = non_abst = 0
    storm_total = storm_false = 0
    confs, corrects = [], []
    for rep, gt, ctype in preds:
        if rep.abstained or rep.hypothesis == INSUFFICIENT:
            abst += 1
        else:
            non_abst += 1
            grounded += bool(rep.cited_evidence)
            is_ok = rep.hypothesis == gt
            correct += is_ok
            confs.append(rep.confidence); corrects.append(is_ok)
        if ctype == "storm":
            storm_total += 1
            storm_false += rep.hypothesis.startswith("systemic")
    return {
        "accuracy": correct / n if n else None,
        "false_conclusion_rate": (storm_false / storm_total) if storm_total else None,
        "grounding_rate": (grounded / non_abst) if non_abst else None,
        "abstention_rate": abst / n if n else None,
        "ece": _ece(confs, corrects, bins),
        "counts": {"n": n, "correct": correct, "abstained": abst,
                   "storm_total": storm_total, "storm_false": storm_false},
    }


def _ci(values, confidence: float) -> dict:
    vals = [v for v in values if v is not None]
    if not vals:
        return {"mean": None, "ci_low": None, "ci_high": None, "n": 0, "values": values}
    arr = np.array(vals, dtype=float); mean = float(arr.mean())
    if arr.size < 2:
        return {"mean": mean, "ci_low": None, "ci_high": None, "n": arr.size, "values": values}
    sem = stats.sem(arr)
    half = float(sem * stats.t.ppf(0.5 + confidence / 2, arr.size - 1)) if sem > 0 else 0.0
    return {"mean": mean, "ci_low": mean - half, "ci_high": mean + half, "n": arr.size, "values": values}


def aggregate(per_seed, confidence: float) -> dict:
    return {m: _ci([d.get(m) for d in per_seed], confidence) for m in METRICS}
