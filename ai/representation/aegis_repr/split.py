"""Train/eval splits, built to avoid the leakage the methodology forbids.

family (primary):   whole incident FAMILIES are held out. Self-supervised
    training sees only the train families plus normal runs; evaluation is on the
    held-out families' runs. This is the unseen-incident-family generalization
    test the roadmap names for M2. Because held-out runs use different seeds and
    different scenario kinds, no near-identical incident straddles the split.

temporal (secondary): earlier time windows train, later windows evaluate
    (EXPERIMENTAL_METHODOLOGY temporal-holdout rule). Because the synthetic
    incidents are time-localized, the cut is placed mid-incident so both sides
    contain incident and normal behaviour; its label-distribution shift is noted
    in MODEL_EVALUATION.md and it is reported as a robustness check, not the
    headline.
"""
from __future__ import annotations

from .config import ALL_FAMILIES


def split_family(segments, heldout_families):
    heldout = set(heldout_families)
    train = [s for s in segments if s.run_kind not in heldout]
    ev = [s for s in segments if s.run_kind in heldout]
    return train, ev


def split_temporal(segments, train_frac: float, n_windows: int):
    cut = int(round(train_frac * n_windows))
    train = [s for s in segments if s.window_idx < cut]
    ev = [s for s in segments if s.window_idx >= cut]
    return train, ev


def train_families(heldout_families) -> list[str]:
    heldout = set(heldout_families)
    return [k for k in ALL_FAMILIES if k not in heldout]
