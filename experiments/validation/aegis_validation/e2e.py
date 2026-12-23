"""End-to-end scenario: one incident driven through all five engines, recording
the ACTUAL output of each. Nothing here is hand-written data — every field is a
real model/engine output on this run. Exported to JSON for the console and
summarized in E2E_SCENARIO.md.

Narrative: a shared-dependency outage hits many merchants at once. M2 flags the
behavioural anomaly; M3 decides it is one shared incident (not coincidental);
M4 investigates the root cause with grounded evidence; M5 forecasts near-future
stress and recommends a policy-bounded intervention with an uplift estimate; M6
recalls similar past incidents from verified experience.
"""
from __future__ import annotations

import numpy as np

from . import _bootstrap  # noqa: F401

# M3 / M4
from aegis_graph.config import CaseMix, CorpusConfig
from aegis_graph.corpus import generate_cases
from aegis_investigate.config import ExperimentConfig as InvConfig, ground_truth
from aegis_investigate.evidence import ALL_TOOLS, build_context
from aegis_investigate.reasoner import StructuredReasoner
# M5
from aegis_world.config import ACTIONS, ForecastConfig, InterventionConfig, PolicyConfig
from aegis_world import forecast as fc
from aegis_world.causal import TLearner
from aegis_world.intervention_sim import generate_episodes
from aegis_world.policy import PolicyEngine
# M6
from aegis_memory.store import EpisodicStore
from aegis_memory.features import case_context, case_feature, fit_scaler, label_of

DECISION_SCENARIO = "shared_dependency_failure"   # an M5 cross-merchant infra episode


def _pick_clearest_systemic(cases, inv):
    """Pick the systemic case that is the clearest cross-merchant incident to walk
    through: broad AND signature-coherent. Both are M2/M3-measured properties of
    the incident (how many merchants are affected, how aligned their signatures
    are) — signal strength, NOT whether any engine gets the answer right."""
    systemic = [c for c in cases if c.case_type == "systemic" and ground_truth(c).startswith("systemic")]
    pool = systemic or cases
    best, best_ctx, best_score = pool[0], build_context(pool[0], inv), -1.0
    for c in pool:
        ctx = build_context(c, inv)
        score = ALL_TOOLS["breadth"](ctx).value * ALL_TOOLS["agreement"](ctx).value
        if score > best_score:
            best, best_ctx, best_score = c, ctx, score
    return best, best_ctx


def _m2_m3_m4(seed: int) -> tuple[dict, dict, dict, object, object]:
    inv = InvConfig(mix=CaseMix(systemic_per_effect=2, storm=2, isolated=2),
                    corpus=CorpusConfig(merchants=50, events_per_run=40_000, window_minutes=180.0,
                                        systemic_size=16, storm_size=9))
    cases = generate_cases(seed, inv.mix, inv.corpus)
    case, ctx = _pick_clearest_systemic(cases, inv)

    anom = [n for n in ctx.nodes if n.anomalous]
    breadth = ALL_TOOLS["breadth"](ctx)
    m2 = {"total_merchants": ctx.total_merchants,
          "anomalous_merchants": len(anom),
          "breadth": round(breadth.value, 3),
          "note": "M2 behavioural signatures flag anomalous (merchant, window) cells; "
                  "no entity ids are used."}

    graph = ctx.graph
    community = ALL_TOOLS["community"](ctx)
    agreement = ALL_TOOLS["agreement"](ctx)
    gt_shared = set(case.shared_group)
    detected = set(graph.merchants)
    inter = len(gt_shared & detected)
    union = len(gt_shared | detected) or 1
    m3 = {"largest_community": int(community.value),
          "signature_agreement": round(agreement.value, 3),
          "ground_truth_shared_merchants": len(gt_shared),
          "detected_coherent_merchants": len(detected),
          "jaccard_vs_truth": round(inter / union, 3),
          "verdict": "one shared incident" if agreement.value >= 0.45 else "coincidental co-anomaly",
          "note": "M3's signature-coherent graph separates a real shared cause from a "
                  "coincidental storm."}

    reasoner = StructuredReasoner(inv.reasoner)
    rep = reasoner.investigate(ctx)
    m4 = {"ground_truth": ground_truth(case),
          "hypothesis": rep.hypothesis,
          "correct": rep.hypothesis == ground_truth(case),
          "confidence": round(rep.confidence, 3),
          "abstained": rep.abstained,
          "reasoning": rep.reasoning,
          "contradictions": rep.contradictions,
          "evidence": [{"name": e.name, "value": round(e.value, 3), "citation": e.citation}
                       for e in rep.cited_evidence]}
    return m2, m3, m4, case, inv


def _m5_forecast(seed: int) -> dict:
    cfg = ForecastConfig(merchants=24, events_per_run=40_000, runs_per_seed=4, epochs=30)
    ds = fc.make_dataset(seed, cfg)
    ar = fc.ARLite().fit(ds)
    gru = fc.SeqGRU(cfg).fit(ds)
    # A representative stressed merchant: ~80th percentile of next-window failure
    # (rising stress the model can track, not an unforeseeable one-off spike).
    order = np.argsort(ds.yte[:, 0])
    i = int(order[min(len(order) - 1, int(0.8 * len(order)))])
    mean0, std0 = float(ds.mean[0]), float(ds.std[0])

    def raw(v):   # de-standardize channel 0 (fail_rate) back to a readable fraction
        return round(float(max(0.0, float(v) * std0 + mean0)), 3)

    z = 1.2816  # 80% interval
    gpred = gru.predict(ds.xte[i:i + 1])[0, 0]
    gsig = gru.sigma(ds.xte[i:i + 1])[0, 0]
    actual = ds.yte[i, 0]
    return {"example": "merchant under rising stress (highest held-out next-window failure)",
            "actual_fail_rate": round(raw(actual), 3),
            "ar_lite_pred_fail_rate": round(raw(ar.predict(ds.xte[i:i + 1])[0, 0]), 3),
            "gru_pred_fail_rate": round(raw(gpred), 3),
            "gru_80pct_interval": [round(raw(gpred - z * gsig), 3), round(raw(gpred + z * gsig), 3)],
            "test_pairs": int(len(ds.xte)),
            "note": "World-model forecast of the next window's failure rate, with the GRU's "
                    "per-input 80% prediction interval. De-standardized to a fraction."}


def _m5_decision(seed: int) -> dict:
    cfg = InterventionConfig(merchants=50, events_per_run=30_000, episodes_per_seed=6)
    eps = generate_episodes(seed, cfg)
    target = [e for e in eps if e.scenario == DECISION_SCENARIO]
    if not target:
        return {"note": "no target episode produced this seed"}
    ep = target[0]
    learner = TLearner().fit([e for e in eps if e is not ep])
    cate = learner.cate(ep.x)
    engine = PolicyEngine(PolicyConfig())
    dec = engine.execute_batch(learner, [ep])[0]
    oracle = int(np.argmax(ep.true_cate))
    return {"incident_kind": ep.scenario,
            "estimated_uplift": {ACTIONS[j]: round(float(cate[j]), 3) for j in range(len(ACTIONS))},
            "true_uplift": {ACTIONS[j]: round(float(ep.true_cate[j]), 3) for j in range(len(ACTIONS))},
            "recommended": ACTIONS[dec.recommended],
            "executed_after_policy": ACTIONS[dec.executed],
            "policy_note": dec.reason,
            "oracle_best": ACTIONS[oracle],
            "recommended_matches_oracle": dec.executed == oracle,
            "note": "Counterfactual uplift per action (held-out true effect shown for "
                    "comparison only); the deterministic policy layer bounds execution."}


def _m6_memory(seed: int, inv: InvConfig) -> dict:
    # Build a corpus of past incidents with recurring families; verify them into a
    # store; retrieve for a fresh systemic case held out of the store.
    cases = generate_cases(seed + 1, CaseMix(systemic_per_effect=4, storm=4, isolated=3), inv.corpus)
    ctxs = [case_context(c, inv) for c in cases]
    scaler = fit_scaler(ctxs)
    # Hold out the last systemic case as the query; everything else is verified memory.
    q_idx = max((i for i, c in enumerate(cases) if c.case_type == "systemic"), default=len(cases) - 1)
    store = EpisodicStore(scaler)
    for i, (c, ctx) in enumerate(zip(cases, ctxs)):
        if i != q_idx:
            store.add_verified(case_feature(ctx), label_of(c))
    query_case, query_ctx = cases[q_idx], ctxs[q_idx]
    qfeat = case_feature(query_ctx)
    nbrs = store.retrieve(qfeat, k=5, tau=2.5)
    kind, conf, n = store.vote(qfeat, k=5, tau=2.5, majority=0.5)
    return {"query_true_kind": label_of(query_case),
            "store_usable_episodes": store.stats()["usable"],
            "retrieved_neighbours": [{"kind": k, "distance": round(d, 3)} for k, d in nbrs],
            "memory_vote": kind, "vote_confidence": round(conf, 3),
            "vote_matches_truth": kind == label_of(query_case),
            "note": "Only verified outcomes are retrievable (contamination guard); the vote "
                    "recalls prior experience of a similar incident."}


def run_e2e(seed: int = 1, log=print) -> dict:
    log(f"E2E scenario (seed {seed})…")
    m2, m3, m4, case, inv = _m2_m3_m4(seed)
    scenario = ground_truth(case)
    log(f"  incident = {scenario}; M2/M3/M4 done; forecasting…")
    m5f = _m5_forecast(seed)
    log("  M5 forecast done; decision…")
    m5d = _m5_decision(seed)
    log("  M5 decision done; memory…")
    m6 = _m6_memory(seed, inv)
    log("  M6 memory done.")
    return {"seed": seed, "scenario": scenario,
            "engine2_representation": m2, "engine3_cross_merchant": m3,
            "engine4_investigation": m4, "engine5_forecast": m5f,
            "engine6_decision": m5d, "engine7_memory": m6}
