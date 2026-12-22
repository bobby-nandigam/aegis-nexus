# Limitations & Honest Status — AEGIS Nexus

This is the authoritative ledger of what exists versus what is planned. It is
updated every milestone. If something is not listed as implemented here, it is
**not** implemented, regardless of how any other document reads.

_Last updated: M0 (foundations)._

## Implemented right now

- Repository skeleton and directory structure (per the architecture).
- Design & governance documents: product spec, system architecture, canonical
  event schema (human reference), AI research plan, security model, tenant
  isolation/privacy model, experimental methodology, roadmap, risk log, two ADRs.
- Repo hygiene: `.gitignore`, `.env.example` (placeholders only), MIT license,
  contributing guide with the non-negotiable engineering rules.

## NOT yet implemented (planned, by milestone)

- **Any machine-learning code or trained model** — none exists. (M2+)
- Payment simulator / synthetic network / event generation. (M1)
- Go ingestion, normalization, idempotency, tenant-boundary enforcement. (M1)
- JSON Schema files under `schemas/`. (M1)
- Postgres storage + event replay. (M1)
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
