"""Run the full M5 experiment across seeds.

Engine 5 (world model): build per-merchant series → temporal holdout → fit the
four forecasters → metrics → ablation #4 (seq_gru vs persistence).

Engine 6 (decision): generate interventional episodes → stratified train/test
split → fit the six decision systems → policy-bounded simulated execution →
metrics → ablation #5 (dr_learner vs fixed policy).

Every number is produced here; nothing is hand-entered.
"""
from __future__ import annotations

import math
import random

import numpy as np

from . import causal, decision_eval, forecast, world_eval
from .config import ExperimentConfig
from .intervention_sim import generate_episodes
from .policy import PolicyEngine
from .stats import ablation, aggregate


def _set_seeds(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed % (2**32 - 1))
    try:
        import torch
        torch.manual_seed(seed)
    except Exception:
        pass


def _stratified_split(episodes, test_frac: float, seed: int):
    rng = random.Random(seed)
    by_kind: dict[str, list[int]] = {}
    for i, e in enumerate(episodes):
        by_kind.setdefault(e.scenario, []).append(i)
    train, test = [], []
    for _k, idxs in sorted(by_kind.items()):
        idxs = idxs[:]
        rng.shuffle(idxs)
        k = math.ceil(test_frac * len(idxs))
        test += idxs[:k]
        train += idxs[k:]
    return sorted(train), sorted(test)


def run_forecast_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    ds = forecast.make_dataset(seed, cfg.forecast)
    systems = forecast.build_forecasters(cfg.forecast)
    results = {}
    for name, s in systems.items():
        s.fit(ds)
        results[name] = world_eval.evaluate_system(s, ds, cfg.forecast.pi_coverage)
    log(f"  [E5] seed {seed}: {len(ds.xtr)} train / {len(ds.xte)} test forecast pairs")
    return results


def run_decision_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    episodes = generate_episodes(seed, cfg.intervention)
    tr_idx, te_idx = _stratified_split(episodes, cfg.intervention.test_frac, seed)
    train = [episodes[i] for i in tr_idx]
    test = [episodes[i] for i in te_idx]
    engine = PolicyEngine(cfg.policy)
    systems = causal.build_systems(seed)
    results = {}
    for name, s in systems.items():
        s.fit(train)
        results[name] = decision_eval.evaluate_system(
            name, s, test, engine, cfg.eval.sign_threshold)
    results["_reference"] = decision_eval.reference_values(test, cfg.eval.sign_threshold)
    kinds = {}
    for e in test:
        kinds[e.scenario] = kinds.get(e.scenario, 0) + 1
    log(f"  [E6] seed {seed}: {len(train)} train / {len(test)} test episodes; test={kinds}")
    return results


def run_experiment(cfg: ExperimentConfig, log=print) -> dict:
    log(f"M5 experiment: seeds={list(cfg.seeds)}")
    conf = cfg.eval.ci_confidence

    e5_seeds, e6_seeds = [], []
    for s in cfg.seeds:
        _set_seeds(s)
        e5_seeds.append(run_forecast_seed(s, cfg, log))
        _set_seeds(s)
        e6_seeds.append(run_decision_seed(s, cfg, log))

    e5 = {
        "aggregates": {name: aggregate([ps[name] for ps in e5_seeds], world_eval.METRICS, conf)
                       for name in forecast.SYSTEMS},
        "ablation_seqgru_vs_persistence": ablation(
            e5_seeds, forecast.FULL_SYSTEM, forecast.ABLATED_SYSTEM, world_eval.METRICS, conf),
        "per_seed": e5_seeds,
    }

    e6 = {
        "aggregates": {name: aggregate([ps[name] for ps in e6_seeds], decision_eval.METRICS, conf)
                       for name in causal.SYSTEMS},
        "reference": aggregate([ps["_reference"] for ps in e6_seeds],
                               ("none_value", "oracle_value"), conf),
        "ablation_dr_vs_fixed": ablation(
            e6_seeds, causal.FULL_SYSTEM, causal.ABLATED_SYSTEM, decision_eval.METRICS, conf),
        "per_seed": e6_seeds,
    }

    return {"config": cfg.to_dict(), "engine5_world_model": e5,
            "engine6_decision": e6}
