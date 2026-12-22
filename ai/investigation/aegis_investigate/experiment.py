"""Run the full M4 experiment: cases → evidence → reasoners → evaluate → ablation #3.

Cases are split train/test (stratified by type). The single-pass baseline is fit
on TRAIN; all reasoners are evaluated on TEST. Ablation #3 = structured − ablated.
Every number comes from a run.
"""
from __future__ import annotations

import math
import random

import numpy as np
from aegis_graph.corpus import generate_cases

from .config import ExperimentConfig, ground_truth
from .evaluate import METRICS, aggregate, evaluate_system
from .evidence import build_context
from .reasoner import AblatedReasoner, SingleShotReasoner, StructuredReasoner

SYSTEMS = ("structured", "single_shot", "ablated")
FULL_SYSTEM = "structured"
ABLATED_SYSTEM = "ablated"


def _set_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed % (2**32 - 1))


def _stratified_split(cases, frac: float = 0.5):
    by_type: dict[str, list[int]] = {}
    for i, c in enumerate(cases):
        by_type.setdefault(c.case_type, []).append(i)
    train, test = [], []
    for _t, idxs in sorted(by_type.items()):
        k = math.ceil(frac * len(idxs))
        train += idxs[:k]; test += idxs[k:]
    return sorted(train), sorted(test)


def run_one_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    _set_seeds(seed)
    cases = generate_cases(seed, cfg.mix, cfg.corpus)
    contexts = [build_context(c, cfg) for c in cases]
    gts = [ground_truth(c) for c in cases]
    train_idx, test_idx = _stratified_split(cases)

    single = SingleShotReasoner().fit([contexts[i] for i in train_idx], [gts[i] for i in train_idx])
    reasoners = {
        "structured": StructuredReasoner(cfg.reasoner),
        "single_shot": single,
        "ablated": AblatedReasoner(cfg.reasoner),
    }

    results = {}
    for name, r in reasoners.items():
        preds = [(r.investigate(contexts[i]), gts[i], cases[i].case_type) for i in test_idx]
        results[name] = evaluate_system(preds, cfg.eval.calibration_bins)

    test_types: dict[str, int] = {}
    for i in test_idx:
        test_types[cases[i].case_type] = test_types.get(cases[i].case_type, 0) + 1
    log(f"  seed {seed}: {len(cases)} cases ({len(train_idx)} train / {len(test_idx)} test); test={test_types}")
    return {"seed": seed, "n_train": len(train_idx), "n_test": len(test_idx),
            "test_types": test_types, "systems": results}


def run_experiment(cfg: ExperimentConfig, log=print) -> dict:
    log(f"M4 experiment: seeds={list(cfg.seeds)}")
    per_seed = [run_one_seed(s, cfg, log) for s in cfg.seeds]
    aggregates = {name: aggregate([ps["systems"][name] for ps in per_seed], cfg.eval.ci_confidence)
                  for name in SYSTEMS}

    from .evaluate import _ci
    ablation = {}
    for m in METRICS:
        deltas = []
        for ps in per_seed:
            a, b = ps["systems"][FULL_SYSTEM].get(m), ps["systems"][ABLATED_SYSTEM].get(m)
            deltas.append(None if (a is None or b is None) else a - b)
        ablation[m] = _ci(deltas, cfg.eval.ci_confidence)

    return {"config": cfg.to_dict(), "per_seed": per_seed,
            "aggregates": aggregates, "ablation_structured_vs_ablated": ablation}
