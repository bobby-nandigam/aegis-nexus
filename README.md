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

> **Status: complete through M7 — all eight milestones (M0–M7) built, tested and evaluated.**
> Seven AI engines (representation learning; temporal-graph cross-merchant
> discovery; autonomous investigation; world-model forecasting; counterfactual
> decision intelligence; episodic memory + continuous learning), a deterministic
> Go ingestion / policy / execution core kept strictly separate from the learned
> layer, and a React/TypeScript console that renders only real exported engine
> outputs.
>
> **▶ Live console: https://aegis-nexus-console.vercel.app**
>
> Every core AI engine ships an *ablation test* that removes it and measures the
> capability lost. Of six ablations, **three are statistically-clear wins**
> (autonomous investigation, world model, decision intelligence); the other three
> are reported exactly as measured — including where the learned component does
> *not* beat a simpler hand-crafted baseline. No fabricated metrics. See
> [docs/LIMITATIONS.md](docs/LIMITATIONS.md) for the authoritative
> implemented-vs-planned ledger, [docs/experiments/](docs/experiments/) for every
> generated result, and [SUBMISSION.md](SUBMISSION.md) for a five-minute
> reviewer's guide.
>
> Reproduce any engine's run yourself from [SUBMISSION.md](SUBMISSION.md#reproduce-it);
> the M1 event pipeline alone runs via [scripts/run_m1_demo.sh](scripts/run_m1_demo.sh).
> Nothing here is described as implemented until it is.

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

Milestone-driven; work stopped for review after each milestone. **All milestones
M0–M7 are complete**: foundations; event infrastructure + simulator;
representation learning (Engine 1); temporal-graph cross-merchant discovery
(Engines 2–3); autonomous investigation (Engine 4); the world model +
counterfactual decision intelligence (Engines 5–6); episodic memory + continuous
learning (Engine 7); and the product interface + validation (a React/TS console
over an end-to-end scenario, a cross-engine benchmark, and the systematic
AI-removal ablations #1–#6). Of the six ablations, three are CI-clear wins (#3
investigation, #4 world model, #5 decision); the rest are reported as measured,
not inflated. The authoritative implemented-vs-planned ledger is
[docs/LIMITATIONS.md](docs/LIMITATIONS.md); results live in
[docs/experiments/](docs/experiments/); full plan:
[docs/DEVELOPMENT_ROADMAP.md](docs/DEVELOPMENT_ROADMAP.md).

## License

[MIT](LICENSE).
