"""Window the raw event stream into (merchant, time-window) segments.

A segment is the behaviour of ONE merchant over ONE fixed time window: an ordered
list of its events. The segment's ground-truth label is the incident active in
that window that affects that merchant (by scenario kind), else "normal". Labels
are attached here for evaluation only; the self-supervised models never read them.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .config import CorpusConfig
from .corpus import Run

NORMAL = "normal"

# Must match aegis_sim.generate.EPOCH.
_EPOCH = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)


@dataclass(slots=True)
class Segment:
    run_id: str
    run_kind: str
    seed: int
    merchant: str
    window_idx: int
    t_start_s: float
    t_end_s: float
    events: list[dict]      # ordered by (ts, seq)
    label: str              # incident kind, or "normal"
    shared: bool | None     # ground-truth shared flag of the labelling incident


def _ts_seconds(ts: str) -> float:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return (dt - _EPOCH).total_seconds()


def _overlap(a0: float, a1: float, b0: float, b1: float) -> float:
    return max(0.0, min(a1, b1) - max(a0, b0))


def segment_run(run: Run, cfg: CorpusConfig) -> list[Segment]:
    win_s = cfg.window_minutes * 60.0
    # Bucket events by (merchant, window).
    buckets: dict[tuple[str, int], list[tuple[float, int, dict]]] = {}
    for ev in run.events:
        t = _ts_seconds(ev["ts"])
        w = int(t // win_s)
        buckets.setdefault((ev["merchant"], w), []).append((t, ev["seq"], ev))

    out: list[Segment] = []
    for (merchant, w), items in buckets.items():
        if len(items) < cfg.min_events_per_segment:
            continue
        items.sort(key=lambda x: (x[0], x[1]))
        events = [it[2] for it in items]
        w0, w1 = w * win_s, (w + 1) * win_s

        # Choose the incident with the most temporal overlap that affects this merchant.
        label, shared, best = NORMAL, None, 0.0
        for inc in run.incidents:
            if merchant not in inc.affected_merchants:
                continue
            ov = _overlap(w0, w1, inc.start_s, inc.end_s)
            if ov > best:
                best, label, shared = ov, inc.kind, inc.shared
        out.append(Segment(
            run_id=run.run_id, run_kind=run.kind, seed=run.seed, merchant=merchant,
            window_idx=w, t_start_s=w0, t_end_s=w1, events=events,
            label=label, shared=shared,
        ))
    return out


def segment_corpus(runs: list[Run], cfg: CorpusConfig) -> list[Segment]:
    segs: list[Segment] = []
    for run in runs:
        segs.extend(segment_run(run, cfg))
    return segs
