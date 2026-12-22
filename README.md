# AEGIS Nexus

**Autonomous AI Payment Network Intelligence** — an AI-native intelligence layer
for payment infrastructure.

AEGIS Nexus learns how payment infrastructure *behaves* from event streams,
discovers previously unknown failure patterns across independent merchants,
autonomously investigates emerging incidents with evidence, predicts how they
may propagate, evaluates candidate interventions, and learns from real outcomes.

It is explicitly **not** a threshold monitor, a generic anomaly detector, an
analytics dashboard, or an LLM wrapper over payment APIs. The intelligence is
learned and agentic; the safety, accounting, authorization and execution layers
are deterministic — and the two are kept strictly separate.

> **Status: M0 — Foundations (in progress).**
> This repository currently contains the architecture, schemas, security and
> privacy model, experimental methodology, and roadmap. **No machine-learning
> code has been written yet.** See [docs/LIMITATIONS.md](docs/LIMITATIONS.md)
> for an honest, continuously-updated account of what exists versus what is
> planned. Nothing here is described as implemented until it is.

## The problem

Payment failures are distributed across merchants, methods, issuers, processors,
gateways, webhooks and settlement. A set of seemingly unrelated failures can
share one underlying cause — or can be genuinely unrelated coincidences.
Threshold monitoring catches configured violations; conventional ML catches
statistical anomalies. Neither discovers unknown cross-merchant relationships,
actively gathers missing evidence, revises explanations, predicts propagation,
and learns which interventions actually help. AEGIS Nexus targets that gap.

## Guarantees this project holds itself to

- **AI-native, provably.** Every core AI component ships with an ablation test
  stating which capability disappears when it is removed. See
  [docs/experiments/EXPERIMENTAL_METHODOLOGY.md](docs/experiments/EXPERIMENTAL_METHODOLOGY.md).
- **Evidence before claims.** No fabricated metrics, no random values standing in
  for intelligence, no speculative root cause presented as fact. The system is
  allowed to answer "insufficient evidence."
- **Privacy by construction.** Strict tenant isolation; no merchant ever reads
  another's raw data. See [docs/security/TENANT_ISOLATION.md](docs/security/TENANT_ISOLATION.md).
- **Deterministic safety.** AI recommends; it never directly executes
  unrestricted financial actions. A policy engine authorizes everything.
- **Honest labelling** of simulated data vs real integrations vs predicted
  results vs experimentally validated results.

## Architecture at a glance

A modular monolith in Go (ingestion, API, policy, execution) plus a Python AI
service (models, graph learning, investigation, prediction, memory), with
PostgreSQL for metadata/audit and Redis for ephemeral state. Heavier
infrastructure (ClickHouse, Redpanda/Kafka, graph-NN libraries, a React
frontend) is introduced only when a milestone demonstrably needs it, with the
justification recorded in [docs/decisions](docs/decisions). Full design:
[docs/architecture/SYSTEM_ARCHITECTURE.md](docs/architecture/SYSTEM_ARCHITECTURE.md).

## Documentation

See [docs/README.md](docs/README.md) for the full index and the written/pending
status of each document. Start with
[docs/product/PRODUCT_SPEC.md](docs/product/PRODUCT_SPEC.md) and the
[architecture](docs/architecture/SYSTEM_ARCHITECTURE.md).

## Roadmap

Milestone-driven; work stops for review after each milestone. Current target
after M0 is **M1 — event infrastructure + a seeded synthetic payment network
(100k events, scalable to 1M)**. Full plan:
[docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md).

## License

[MIT](LICENSE).
