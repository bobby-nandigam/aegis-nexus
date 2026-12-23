"""Build the incident stream.

Cases come from the M3 corpus (systemic over three effects, coincidental storms,
isolated regressions), so incident *families recur* naturally across the stream.
They are shuffled into an arrival order, and each is assigned a verification flag
(whether its true outcome gets confirmed, and thus becomes a usable label after
it is processed). A separate calibration pool — generated from a disjoint seed
and never scored — fits the distance scaler.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from . import _bootstrap  # noqa: F401
from aegis_graph.corpus import generate_cases

from .features import case_context, case_feature, fit_scaler, label_of


@dataclass(slots=True)
class StreamItem:
    ctx: object      # IncidentContext
    feat: object     # np.ndarray evidence vector
    label: str       # ground-truth kind
    case_type: str   # systemic | storm | isolated
    verified: bool   # does this case's outcome get confirmed?


@dataclass(slots=True)
class StreamData:
    items: list[StreamItem]
    scaler: object


def build_stream(seed: int, cfg) -> StreamData:
    icfg = cfg.invest()

    # Calibration pool (disjoint seed) → distance scaler. Never scored.
    cal_cases = generate_cases(seed + 9973, cfg.mix, cfg.corpus)[: cfg.memory.calibration_cases]
    cal_ctx = [case_context(c, icfg) for c in cal_cases]
    scaler = fit_scaler(cal_ctx)

    cases = generate_cases(seed, cfg.mix, cfg.corpus)
    rng = random.Random(seed)
    rng.shuffle(cases)

    items: list[StreamItem] = []
    for c in cases:
        ctx = case_context(c, icfg)
        items.append(StreamItem(ctx=ctx, feat=case_feature(ctx), label=label_of(c),
                                case_type=c.case_type, verified=(rng.random() < cfg.memory.p_verify)))
    return StreamData(items=items, scaler=scaler)
