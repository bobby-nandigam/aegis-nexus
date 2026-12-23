# Limitations & Honest Status — AEGIS Nexus

This is the authoritative ledger of what exists versus what is planned. It is
updated every milestone. If something is not listed as implemented here, it is
**not** implemented, regardless of how any other document reads.

_Last updated: M7 (product interface + validation; all milestones complete)._

## Implemented right now

**M0 — foundations**
- Repository skeleton and directory structure; all M0 design & governance docs
  (product spec, system architecture, event schema, AI research plan, security
  model, tenant isolation, experimental methodology, roadmap, risk log, ADRs).
- Repo hygiene: `.gitignore`, `.env.example` (placeholders only), MIT license,
  contributing guide with the non-negotiable engineering rules.

**M1 — event infrastructure + simulator**
- **Seeded, deterministic payment simulator** (`services/simulation-engine`,
  std-lib Python): 100-merchant network, heavy-tailed traffic, realistic
  lifecycles, missing/duplicate webhooks, incident scenarios with hidden labels
  kept in a separate file. Verified: 100k events at ~40k/s; scales to 1M.
- **Go ingestion service** (`cmd/ingest-api`): normalization (exact amount →
  bucket, PII dropped, unknown JSON fields rejected), **idempotent** store
  (verified: re-ingesting 100,002 events inserted 0), **tenant-scoped** reads
  (verified: no cross-tenant leakage), health/readiness, embedded migrations.
- **Postgres storage + replay** (`cmd/replay`): deterministic ordered,
  tenant-scoped event feed (verified: 99,538 rows streamed; unknown tenant → 0).
- JSON Schemas (`schemas/events/`), `docker-compose.yml`, reproducible demo
  (`scripts/run_m1_demo.sh`).
- Tests: Go unit (normalization/buckets) + Go integration (idempotency, tenant
  isolation, replay order) + Python (determinism, no-label-leakage, volume).

**M2 — representation learning + classical baseline + ablation #1**
- **`ai/representation`** (PyTorch CPU, Python 3.12): self-supervised event-
  sequence representation learning. Segments the M1 stream into
  `(merchant, time-window)` units; tokenizes behaviour only (type/status/error/
  method + latency & webhook-delay buckets), **never** entity ids.
- Systems compared head-to-head: hand-crafted-feature **baseline** vs four
  learned readouts — masked-event (hidden mean⊕max), contrastive (hidden),
  **masked-surprise** (the model's reconstruction-error signature), and
  masked-combined (hidden ⊕ surprise). Evaluated on held-out incident families
  (primary) and a temporal holdout (secondary) with clustering (ARI/NMI/purity)
  and retrieval (P@k) metrics, mean ± 95% CI over 3 seeds. Results:
  `docs/experiments/MODEL_EVALUATION.md`.
- **Ablation #1** ("no learned representation" ≡ baseline) implemented and
  enforced in code (`tests/test_ablation_contract.py`). Result:
  `docs/experiments/ABLATION_STUDY.md`.
- **Honest M2 finding:** after an Engine-1 redesign (anomaly-aware pooling +
  reconstruction-error representation), the learned-model **surprise** readout
  nearly matches the baseline on incident retrieval (P@k Δ≈−0.07, overlapping
  CIs) and far exceeds naive SSL embeddings — but **no** learned system shows a
  CI-positive gain over the baseline, and all lag on clustering. Recorded as-is:
  the learned density model carries real AI-native signal yet does not surpass
  hand-crafted features at this scale. **Not** a validated capability claim.
- Tests: 21 Python unit/contract tests (tokenization, segmentation, features,
  eval metrics, determinism, surprise, ablation contract).

**M3 — temporal-graph intelligence + cross-merchant discovery + ablation #2**
- **`ai/temporal_graph`** (PyTorch CPU, Python 3.12; reuses M2 for anomaly
  scoring). Per `(merchant, window)` behavioural-shift signatures → a temporal
  co-anomaly graph (edges = same-window + similar-signature) → a compact GCN
  trained unsupervised with Deep Graph Infomax (**hand-rolled, no
  PyTorch-Geometric**, per ADR 0002). Operates on pseudonymous per-merchant
  signals only — never routing ids.
- Task posed by **M3-local** scenarios (M1 sim unchanged): systemic (coherent
  subset = shared), coincidental storm (co-timed, diverse signatures = not
  shared; the false-correlation trap), isolated. Systems: `local` (count),
  `correlation` (non-graph), `graph_raw` (signature; ablation-#2 system),
  `graph_gnn` (full). Metrics: shared-incident P/R/F1, group Jaccard,
  false-correlation rate; mean ± 95% CI over 5 seeds.
- **Ablation #2** ("remove learned graph representation" = graph_raw) in code.
  Results: `docs/experiments/CROSS_MERCHANT_EVALUATION.md`.
- **Honest M3 finding:** the cross-merchant **graph** meets the deliverable —
  it rejects coincidental storms (false-corr ≈0.30) where count/correlation
  cannot (≈0.90–1.0), F1 ≈0.71 vs 0.44–0.60. But the **learned GNN is NOT
  justified**: `graph_gnn` is CI-worse than `graph_raw` on precision. The
  structured signature graph provides the capability; the GNN does not add to
  it. **Not** a validated claim that the learned graph representation helps.
- Tests: 11 Python tests (corpus/anomaly, graph/GNN determinism, detection,
  evaluation).

**M4 — autonomous investigation + ablation #3**
- **`ai/investigation`** (Python 3.12, **no torch** — the reasoner is symbolic/
  probabilistic; reuses M2/M3). A focused 4-D behavioural signature (fail-rate,
  latency, webhook-delay, webhook-drop) feeds read-only evidence tools (breadth,
  coherent-community, signature agreement, dominant effect, onset synchrony).
- **Pluggable reasoner** (`reasoner.Reasoner`): `StructuredReasoner` (iterative
  evidence gathering, competing hypotheses, explicit contradiction rule,
  confidence, "insufficient evidence" path) is implemented; an LLM reasoner can
  be dropped behind the same interface and the best chosen in production.
- Compared vs a trained single-pass baseline and vs **ablation #3** (hypothesis
  engine removed → breadth-only). Metrics: root-cause accuracy, storm
  false-conclusion rate, evidence-grounding, abstention, calibration (ECE);
  mean ± 95% CI over 5 seeds. Results: `docs/experiments/INVESTIGATION_EVALUATION.md`.
- **Honest M4 finding (first clear AI-native win):** ablation #3 is CI-clear
  positive — removing the hypothesis engine measurably hurts (accuracy +0.35,
  false-conclusion −0.50). The structured engine also beats the single-pass
  baseline (accuracy 0.63 vs 0.50; false-conclusion 0.00 vs 0.20; ECE 0.19 vs
  0.27), is 100% evidence-grounded, and never blames a shared cause on a storm.
- Tests: 8 Python tests (evidence, reasoners, evaluation).

**M5 — world model + counterfactual decision intelligence + ablations #4, #5**
- **`ai/world_model`** (`aegis_world`; PyTorch CPU + scikit-learn, Python 3.12;
  reuses M2 features and the frozen M1 simulator). One package for both engines;
  `ai/causal_inference` and `ai/decision_intelligence` carry pointer READMEs to it.
- **Engine 5 — learned predictive world model** (`forecast.py`, `world_eval.py`).
  Per-merchant next-window forecasting of four behavioural channels on a strict
  temporal holdout, through clean + incident regime shifts. Systems: persistence
  (= ablation #4), moving average, AR-lite (ridge), and a compact **GRU** with a
  Gaussian-NLL head giving per-input **calibrated prediction intervals**.
  Metrics: RMSE, MAE, interval coverage, interval width; mean ± 95% CI over 5
  seeds. **Ablation #4** (remove the world model → persistence) enforced in code.
- **Honest M5 Engine-5 finding:** the GRU is **CI-better than the no-model
  ablation** (persistence) on RMSE (−0.22) and MAE (−0.14) with CI-sharper
  intervals at matched coverage — a real capability. It does **not** beat the
  classical AR-lite baseline on point error (CIs overlap); its distinct value is
  the calibrated per-input interval. Results: `docs/experiments/WORLD_MODEL_EVALUATION.md`.
- **Engine 6 — counterfactual decision intelligence** (`intervention_sim.py`,
  `causal.py`, `policy.py`, `decision_eval.py`). Episodes are genuinely
  incident-affected `(merchant, window)` cells from M1; covariates are real M2
  signatures. Treatment effects, a **confounded** logging policy (severity →
  aggressive action), **failed interventions** (80% success) and **delayed
  (censored) outcomes** come from a documented DGP whose true effects are held
  out of estimation (scoring only); confounding is through an **observed**
  covariate (correctable — no claim about hidden confounding). Systems: naive
  correlate, S-/T-learner, DR-learner (doubly-robust; nominal full system),
  fixed policy (= ablation #5), random policy. A **deterministic** policy layer
  (safety allowlist, min-uplift gate, opt-in rate limit) bounds the learned
  engine's recommendations and performs **simulated execution with outcome
  tracking**. Metrics: PEHE, sign-error, decision accuracy, policy value/regret;
  mean ± 95% CI over 5 seeds. **Ablation #5** (remove the adaptive model → fixed
  policy) enforced in code.
- **Honest M5 Engine-6 finding:** acting on learned effects **CI-beats** the
  non-learning fixed policy (decision-accuracy +0.39, policy value +0.04, regret
  −0.04) — learning from outcomes earns its place. Covariate-adjusted uplift
  (S-/T-learner, PEHE ~0.04) CI-beats the naive "recovered-after-we-acted"
  correlate (0.078) and decides better (~0.97 vs 0.82). The **doubly-robust
  layer does not** beat the simpler S-/T-learners at this scale — the capability
  is the covariate adjustment, not the DR machinery (same shape as M2/M3).
  Results: `docs/experiments/DECISION_EVALUATION.md`.
- Tests: 16 Python tests (ablation contracts #4/#5, DGP determinism/positivity/
  confounding, forecasting, estimators + policy bounds, experiment smoke).

**M6 — episodic memory + continuous learning + ablation #6**
- **`ai/memory`** (`aegis_memory`; Python 3.12, **no torch** — nearest-neighbour
  retrieval over M4's evidence vector; reuses M4/M3/M2 + the frozen M1 sim).
- **Engine 7** (`stream.py`, `features.py`, `store.py`, `augmented.py`,
  `evaluate.py`). A stream of recurring incidents (M3 systemic / storm / isolated)
  arrives in shuffled order; each is verified with prob 0.7 and, only then, written
  to an **episodic store** as a usable label. The retrieval key is M4's 5-D
  evidence vector; a neighbour is usable only if verified or human-corrected.
- **Memory-augmented investigator** vs **memoryless M4** (= ablation #6).
  Arbitration is conservative: precedent resolves abstentions and overturns the
  engine only when strong (close neighbour, high-agreement weighted vote, ≥ the
  engine's confidence); a confident grounded conclusion is never overridden on
  weak memory. Pure kNN recall is deliberately not used (measured less reliable
  than the engine on storms). Metrics: overall/early/late accuracy, learning
  gain, abstention and memory-use rates; mean ± 95% CI over 5 seeds.
- **Safety, built in and demonstrated:** contamination guard (unverified agent
  conclusions never become usable labels — enforced in `store.py`, verified in
  tests; a careless store that trusts them shows no accuracy gain here), human
  corrections (override stored labels), and **versioned rollback** (a
  contamination burst dropping held-out retrieval accuracy ~0.78→0.68 is detected
  and rolled back to the pre-burst snapshot, restored exactly, in the seeds where
  the drop crosses the trigger).
- **Honest M6 finding:** memory improves late-stream (warm) accuracy to ~0.74 vs
  the memoryless ~0.66 (+0.082) and overall accuracy +0.044, and is **never worse**
  on any seed — but at 5 seeds the CIs include zero, so the gain is **consistent
  but not CI-clear** (same shape as M2/M3). Results:
  `docs/experiments/MEMORY_EVALUATION.md`.
- Tests: 9 Python tests (ablation-#6 contract, store guard/correction/retrieval/
  rollback, stream determinism + recurrence, experiment smoke).

**M7 — product interface + validation**
- **`experiments/validation`** (`aegis_validation`; a superset venv so one process
  imports and runs all five engines). Three harnesses, all producing real numbers:
  - **End-to-end scenario** (`e2e.py`) — one incident driven through every engine,
    recording each engine's ACTUAL output (representation → cross-merchant graph →
    investigation → forecast + decision → memory). The walk-through incident is
    chosen by signal strength (broadest, most signature-coherent systemic case),
    never by whether an engine gets it right. Result: `docs/experiments/E2E_SCENARIO.md`
    + `frontend/public/data/validation_report.json`.
  - **Cross-engine benchmark + systematic ablation summary** (`benchmark.py`) —
    re-runs each engine's own experiment and collects the real ablation #1–#6
    deltas with CI-based verdicts. Result: `docs/experiments/BENCHMARK_RESULTS.md`.
  - **Performance** (`perf.py`) — measured on this machine: simulator event-gen
    throughput, investigation latency, world-model training time, memory-retrieval
    latency. (Go ingestion throughput remains the M1 DB-backed figure, cited not
    re-run.)
- **React/TS enterprise console** (`frontend/`, Vite + React 18 + TS, ADR 0002):
  six views (Network Console, Investigation, Network Graph, Prediction & Decision,
  Memory, Benchmarks) rendering the exported **real** outputs — no fabricated data,
  no live backend. Type-checks strict; builds to a static bundle.
- **`docs/DEPLOYMENT.md`** generated; honest about what is simulated vs real.
- **Honest M7 finding:** of the six AI-removal ablations, the CI-clear wins are
  **#3** (autonomous investigation, Δacc +0.53), **#4** (learned world model over no
  model, Δrmse −0.22) and **#5** (adaptive decision over a fixed policy, Δacc +0.39).
  **#1** (representation) is CI-*worse* than the hand-crafted baseline (Δ −0.07);
  **#2** (learned graph vs the structured-signature graph, directionally worse) and
  **#6** (episodic memory, directionally positive) are **not CI-clear** at 5 seeds —
  all reported exactly as measured, never inflated.
- Tests: 4 Python tests (all-engines import, numpy sanitizer, verdict logic, perf
  probe); the console is verified by a strict type-check + production build.

## NOT yet implemented (planned / out of scope)

- Integration of the learned engines with the real Go execution/policy services —
  M5's execution/outcome tracking and M6's store are **in-simulation only**; the
  console renders exported outputs, not a live backend.
- Razorpay (or any real payment-processor) integration. (designed for; not wired)
- Deferred infrastructure (Kafka/Redpanda, ClickHouse, Prometheus/Grafana) —
  introduced only when a concrete production need justifies it (ADR-gated).

## Standing honesty constraints

- No metric, accuracy figure, benchmark, or root-cause explanation is reported
  unless a reproducible experiment produced it.
- Simulated data, real integrations, predicted results, and experimentally
  validated results are always labelled distinctly.
- Deferred infrastructure (ClickHouse, Redpanda/Kafka, graph-NN libs, React) is
  not present until an ADR records why a milestone requires it.
