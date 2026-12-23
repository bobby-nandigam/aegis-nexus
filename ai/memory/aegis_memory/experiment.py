"""Run the full M6 experiment across seeds.

For each seed:
  1. Build the incident stream (recurring families; a verification flag per case).
  2. Replay it under the **memoryless** investigator (ablation #6) and the
     **memory** investigator (guarded store). Both see the same stream; only the
     memory system reads/writes the episodic store.
  3. Safety — contamination guard: replay memory with a *careless* store that
     trusts (and partly mislabels) unverified agent conclusions, and compare
     late-stream accuracy to the guarded run.
  4. Safety — rollback: snapshot a clean store, inject a contamination burst of
     wrong usable labels, show retrieval accuracy on a held-out verified probe
     drops, then roll back and show it recovers.

Every number is produced here.
"""
from __future__ import annotations

import random

from . import _bootstrap  # noqa: F401
from aegis_investigate.config import HYPOTHESES

from .augmented import MemoryAugmentedInvestigator, MemorylessInvestigator
from .config import ExperimentConfig
from .evaluate import METRICS, evaluate_run
from .stats import ablation, aggregate, ci
from .store import EpisodicStore
from .stream import build_stream

SYSTEMS = ("memoryless", "memory")


def _record(pred, item) -> dict:
    return {"kind": pred.kind, "abstained": pred.abstained, "used_memory": pred.used_memory,
            "label": item.label, "case_type": item.case_type}


def _replay_memoryless(stream, icfg) -> list[dict]:
    inv = MemorylessInvestigator(icfg)
    return [_record(inv.predict(it.ctx), it) for it in stream.items]


def _replay_memory(stream, icfg, mcfg, store: EpisodicStore,
                   corrupt_rng: random.Random | None = None,
                   corrupt_frac: float = 0.0) -> list[dict]:
    inv = MemoryAugmentedInvestigator(icfg, mcfg)
    records = []
    for it in stream.items:
        pred = inv.predict(it.ctx, it.feat, store)
        records.append(_record(pred, it))
        if it.verified:
            store.add_verified(it.feat, it.label)
        else:
            label = pred.kind
            if corrupt_rng is not None and corrupt_rng.random() < corrupt_frac:
                label = _wrong_kind(it.label, corrupt_rng)
            store.add_unverified(it.feat, label)
    return records


def _wrong_kind(true_kind: str, rng: random.Random) -> str:
    others = [h for h in HYPOTHESES if h != true_kind]
    return rng.choice(others)


def _store_vote_acc(store: EpisodicStore, probe, mcfg) -> float | None:
    if not probe:
        return None
    ok = 0
    for it in probe:
        kind, _c, _n = store.vote(it.feat, mcfg.k, mcfg.tau, 0.0)  # majority=0 → always return top
        ok += int(kind == it.label)
    return ok / len(probe)


def _rollback_demo(stream, scaler, cfg, rng: random.Random) -> dict | None:
    verified = [it for it in stream.items if it.verified]
    if len(verified) < 8:
        return None
    split = len(verified) // 2
    pre, probe = verified[:split], verified[split:]
    store = EpisodicStore(scaler)
    for it in pre:
        store.add_verified(it.feat, it.label)
    good = store.snapshot()
    acc_before = _store_vote_acc(store, probe, cfg.memory)
    # Contamination burst: a flood of wrong labels that slipped through as "usable".
    burst = max(1, int(cfg.safety.burst_multiple * len(pre)))
    for n in range(burst):
        it = pre[n % len(pre)]
        store.add_verified(it.feat, _wrong_kind(it.label, rng))
    acc_after = _store_vote_acc(store, probe, cfg.memory)
    rolled = (acc_before is not None and acc_after is not None
              and acc_before - acc_after >= cfg.safety.rollback_drop)
    if rolled:
        store.rollback_to(good)
    acc_recovered = _store_vote_acc(store, probe, cfg.memory)
    return {"acc_before": acc_before, "acc_after_burst": acc_after,
            "acc_after_rollback": acc_recovered, "rolled_back": float(rolled)}


def run_one_seed(seed: int, cfg: ExperimentConfig, log=print) -> dict:
    icfg = cfg.invest()
    stream = build_stream(seed, cfg)
    n = len(stream.items)

    memoryless = evaluate_run(_replay_memoryless(stream, icfg), cfg.eval.segment_frac)
    memory = evaluate_run(
        _replay_memory(stream, icfg, cfg.memory, EpisodicStore(stream.scaler)),
        cfg.eval.segment_frac)

    # Safety — contamination guard: careless store trusts + partly mislabels unverified.
    careless = EpisodicStore(stream.scaler, trust_unverified=True)
    contaminated = evaluate_run(
        _replay_memory(stream, icfg, cfg.memory, careless,
                       corrupt_rng=random.Random(seed + 1), corrupt_frac=cfg.safety.contamination_frac),
        cfg.eval.segment_frac)

    rollback = _rollback_demo(stream, stream.scaler, cfg, random.Random(seed + 2))

    nverified = sum(it.verified for it in stream.items)
    log(f"  seed {seed}: {n} cases ({nverified} verified); "
        f"memoryless late={memoryless['late_accuracy']:.2f}, memory late={memory['late_accuracy']:.2f}")
    return {"seed": seed, "n": n, "n_verified": nverified,
            "systems": {"memoryless": memoryless, "memory": memory},
            "contaminated": contaminated, "rollback": rollback}


def run_experiment(cfg: ExperimentConfig, log=print) -> dict:
    log(f"M6 experiment: seeds={list(cfg.seeds)}")
    conf = cfg.eval.ci_confidence
    per_seed = [run_one_seed(s, cfg, log) for s in cfg.seeds]

    aggregates = {name: aggregate([ps["systems"][name] for ps in per_seed], METRICS, conf)
                  for name in SYSTEMS}
    abl = ablation([ps["systems"] for ps in per_seed], "memory", "memoryless", METRICS, conf)

    # Safety aggregates.
    guard = {
        "memory_late": aggregate([ps["systems"]["memory"] for ps in per_seed], ("late_accuracy",), conf)["late_accuracy"],
        "contaminated_late": aggregate([ps["contaminated"] for ps in per_seed], ("late_accuracy",), conf)["late_accuracy"],
    }
    rb_keys = ("acc_before", "acc_after_burst", "acc_after_rollback", "rolled_back")
    rbs = [ps["rollback"] for ps in per_seed if ps["rollback"] is not None]
    rollback = {k: ci([r[k] for r in rbs], conf) for k in rb_keys} if rbs else None

    return {"config": cfg.to_dict(), "per_seed": per_seed, "aggregates": aggregates,
            "ablation_memory_vs_memoryless": abl,
            "safety": {"guard": guard, "rollback": rollback}}
