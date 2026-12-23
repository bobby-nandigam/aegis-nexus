"""Reproducible throughput / latency measurements on this machine.

All figures are measured here and now — the simulator's event-generation rate,
the per-case investigation latency, the world-model training time, and the
episodic-memory retrieval latency. The Go ingestion throughput is a separate,
DB-backed benchmark measured in M1 (cited, not re-fabricated here); it needs a
running Postgres and is documented in DEPLOYMENT.md.
"""
from __future__ import annotations

import time

from . import _bootstrap  # noqa: F401


def sim_throughput(target_events: int = 100_000) -> dict:
    from aegis_sim.generate import Config, generate
    from aegis_sim.network import build_network
    from aegis_sim.scenarios import build_incidents
    net = build_network(42, 100, 1)
    cfg = Config(seed=42, merchants=100, tenants=1, target_events=target_events)
    incidents = build_incidents(net, "known", "shared_dependency_failure", cfg.duration_s)
    count = 0

    def sink(_ev):
        nonlocal count
        count += 1

    t0 = time.perf_counter()
    generate(net, incidents, cfg, sink=sink)
    dt = time.perf_counter() - t0
    return {"events": count, "seconds": round(dt, 3), "events_per_s": round(count / dt)}


def investigation_latency(n_cases: int = 12) -> dict:
    from aegis_graph.config import CaseMix, CorpusConfig
    from aegis_graph.corpus import generate_cases
    from aegis_investigate.config import ExperimentConfig as InvCfg
    from aegis_investigate.evidence import build_context
    from aegis_investigate.reasoner import StructuredReasoner
    inv = InvCfg(mix=CaseMix(systemic_per_effect=1, storm=1, isolated=1),
                 corpus=CorpusConfig(merchants=40, events_per_run=20_000, window_minutes=180.0))
    cases = generate_cases(1, inv.mix, inv.corpus)[:n_cases]
    reasoner = StructuredReasoner(inv.reasoner)
    t0 = time.perf_counter()
    for c in cases:
        reasoner.investigate(build_context(c, inv))
    dt = time.perf_counter() - t0
    return {"cases": len(cases), "seconds": round(dt, 3),
            "ms_per_case": round(1000 * dt / max(1, len(cases)), 1)}


def world_model_train(seed: int = 1) -> dict:
    from aegis_world.config import ForecastConfig
    from aegis_world import forecast as fc
    cfg = ForecastConfig(merchants=24, events_per_run=40_000, runs_per_seed=4, epochs=30)
    t0 = time.perf_counter()
    ds = fc.make_dataset(seed, cfg)
    gru = fc.SeqGRU(cfg).fit(ds)
    dt = time.perf_counter() - t0
    t1 = time.perf_counter()
    gru.predict(ds.xte)
    inf = time.perf_counter() - t1
    return {"train_pairs": int(len(ds.xtr)), "fit_seconds": round(dt, 2),
            "inference_ms_for_testset": round(1000 * inf, 1)}


def memory_retrieval_latency(n_store: int = 400, queries: int = 500) -> dict:
    import numpy as np
    from sklearn.preprocessing import StandardScaler
    from aegis_memory.store import EpisodicStore
    rng = np.random.default_rng(0)
    kinds = ["systemic_latency", "systemic_failrate", "coincidental", "merchant_regression"]
    X = rng.normal(size=(n_store, 5))
    store = EpisodicStore(StandardScaler().fit(X))
    for i in range(n_store):
        store.add_verified(X[i], kinds[i % len(kinds)])
    Q = rng.normal(size=(queries, 5))
    t0 = time.perf_counter()
    for q in Q:
        store.vote(q, k=5, tau=2.5, majority=0.5)
    dt = time.perf_counter() - t0
    return {"store_size": n_store, "queries": queries,
            "us_per_query": round(1e6 * dt / queries, 1)}


def run_perf(log=print) -> dict:
    log("[perf] simulator throughput…")
    sim = sim_throughput()
    log(f"        {sim['events_per_s']:,} events/s")
    log("[perf] investigation latency…")
    inv = investigation_latency()
    log("[perf] world-model training…")
    wm = world_model_train()
    log("[perf] memory retrieval latency…")
    mem = memory_retrieval_latency()
    return {"simulator": sim, "investigation": inv, "world_model": wm, "memory": mem}
