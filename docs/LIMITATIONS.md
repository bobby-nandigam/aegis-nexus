# Limitations & Honest Status — AEGIS Nexus

This is the authoritative ledger of what exists versus what is planned. It is
updated every milestone. If something is not listed as implemented here, it is
**not** implemented, regardless of how any other document reads.

_Last updated: M1 (event infrastructure + simulator)._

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

## NOT yet implemented (planned, by milestone)

- **Any machine-learning code or trained model** — none exists. (M2+)
- Representation learning, temporal graph, cross-merchant discovery. (M2–M3)
- Autonomous investigation engine. (M4)
- World model, counterfactual decision intelligence. (M5)
- Episodic memory and continuous learning. (M6)
- Policy engine enforcement and (simulated) execution. (M5)
- Frontend. (M7)
- Any benchmark, evaluation, or ablation **result**. (M2+)
- Razorpay integration. (designed for; implemented when a milestone needs it)

## Standing honesty constraints

- No metric, accuracy figure, benchmark, or root-cause explanation is reported
  unless a reproducible experiment produced it.
- Simulated data, real integrations, predicted results, and experimentally
  validated results are always labelled distinctly.
- Deferred infrastructure (ClickHouse, Redpanda/Kafka, graph-NN libs, React) is
  not present until an ADR records why a milestone requires it.
