"""M6 metrics: does retrieving verified experience improve the investigation,
and does it improve *as experience accumulates* (a learning curve)?

Over the stream (arrival order), per system:
  * overall_accuracy   — predicted kind == ground truth across the whole stream.
  * early_accuracy      — accuracy over the first `segment_frac` of the stream
                          (cold: little/no experience).
  * late_accuracy       — accuracy over the last `segment_frac` (warm).
  * learning_gain       — late − early. The memoryless system cannot improve, so
                          its gain is the noise floor; memory's gain is the
                          experience effect.
  * abstention_rate     — fraction answering "insufficient evidence".
  * memory_use_rate     — fraction of cases resolved via retrieved precedent.
Across seeds: mean ± t-based 95% CI. Ablation #6 = memory − memoryless.
"""
from __future__ import annotations

from aegis_investigate.config import INSUFFICIENT

METRICS = ("overall_accuracy", "early_accuracy", "late_accuracy", "learning_gain",
           "abstention_rate", "memory_use_rate")


def _acc(records) -> float | None:
    if not records:
        return None
    return sum(r["kind"] == r["label"] for r in records) / len(records)


def evaluate_run(records: list[dict], segment_frac: float) -> dict:
    n = len(records)
    seg = max(1, int(segment_frac * n))
    early, late = records[:seg], records[-seg:]
    overall = _acc(records)
    e_acc, l_acc = _acc(early), _acc(late)
    gain = (l_acc - e_acc) if (e_acc is not None and l_acc is not None) else None
    abst = sum(r["kind"] == INSUFFICIENT or r["abstained"] for r in records) / n if n else None
    memuse = sum(r["used_memory"] for r in records) / n if n else None
    return {"overall_accuracy": overall, "early_accuracy": e_acc, "late_accuracy": l_acc,
            "learning_gain": gain, "abstention_rate": abst, "memory_use_rate": memuse}
