# Limitations & Honest Status — AEGIS Nexus

This is the authoritative ledger of what exists versus what is planned. It is
updated every milestone. If something is not listed as implemented here, it is
**not** implemented, regardless of how any other document reads.

_Last updated: M2 (first learned representation model + classical baseline + ablation #1)._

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

## NOT yet implemented (planned, by milestone)

- Temporal graph, cross-merchant discovery. (M3)
- Autonomous investigation engine. (M4)
- World model, counterfactual decision intelligence. (M5)
- Episodic memory and continuous learning. (M6)
- Policy engine enforcement and (simulated) execution. (M5)
- Frontend. (M7)
- Throughput/latency benchmark **results** (BENCHMARK_RESULTS.md). (M7)
- Evaluation/ablation results for engines 2–6 (temporal graph, investigation,
  world model, decision, memory). (M3–M6; Engine 1's exist as of M2.)
- Razorpay integration. (designed for; implemented when a milestone needs it)

## Standing honesty constraints

- No metric, accuracy figure, benchmark, or root-cause explanation is reported
  unless a reproducible experiment produced it.
- Simulated data, real integrations, predicted results, and experimentally
  validated results are always labelled distinctly.
- Deferred infrastructure (ClickHouse, Redpanda/Kafka, graph-NN libs, React) is
  not present until an ADR records why a milestone requires it.
