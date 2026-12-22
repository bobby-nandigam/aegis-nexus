# System Architecture — AEGIS Nexus

## Shape: modular monolith with real seams

AEGIS Nexus is built as two cooperating processes, not a cloud of microservices:

1. **Core (Go)** — ingestion, normalization, tenant/policy enforcement, the API
   gateway, execution coordination. Deterministic and latency-sensitive.
2. **Intelligence (Python/FastAPI)** — representation models, temporal graph
   learning, the investigation engine, the world model, decision intelligence,
   and episodic memory. Asynchronous and compute-bound.

Each logical context owns its own tables and is reachable only through a narrow,
typed interface. The monolith boundary is operational convenience; the context
boundaries are architectural and enforced — no context reads another's tables.
This lets any context be split into its own service later without rewrites. See
[ADR 0001](../decisions/0001-modular-monolith.md).

## Contexts and responsibilities

| Context | Process | Responsibility |
| --- | --- | --- |
| Ingestion | Go | Accept simulated/webhook events; verify signatures; idempotent intake. |
| Normalization | Go | Map raw events to the canonical schema; attach tenant + pseudonymous ids. |
| Privacy / tenant isolation | Go | Enforce tenant boundaries, data minimization, access control on every read. |
| Simulation engine | Python (offline) | Generate the seeded synthetic payment network and incident scenarios. |
| Representation learning | Python | Learn event/sequence embeddings (Engine 1). |
| Temporal graph intelligence | Python | Learn evolving entity relationships; cross-merchant discovery (Engines 2–3). |
| Investigation engine | Python | Typed, multi-round, evidence-based hypothesis investigation (Engine 4). |
| World model | Python | Learned future-state prediction (Engine 5). |
| Decision intelligence | Python | Counterfactual/uplift estimation of interventions (Engine 6). |
| Episodic memory | Python | Store/retrieve incident experience; guarded learning (Engine 7). |
| Policy & safety | Go | Authorize every action; no AI output is authorization. |
| API gateway | Go | AuthN/Z, rate limiting, request routing to core + intelligence. |
| Frontend | React/TS (M7) | Operator-facing consoles. |

## Data stores

- **PostgreSQL** — canonical events (M1), metadata, audit log, policy decisions,
  incident/memory records. Source of truth for anything that must be correct.
- **Redis** — ephemeral state, feature caching, rate-limit buckets.
- **ClickHouse (deferred)** — analytical scans over large event volumes;
  introduced only if Postgres cannot serve the analytical query patterns at the
  target scale, with the trigger recorded in an ADR. M1 uses Postgres (+ local
  columnar files such as Parquet/DuckDB for offline model training).
- **Redpanda/Kafka (deferred)** — introduced when the ingestion→processing path
  needs decoupled streaming/replay beyond what an in-process queue + Postgres
  outbox provides.

## Dataflow (target)

```
simulator ──▶ ingestion(Go) ──▶ normalization(Go) ──▶ Postgres (canonical events)
                                         │
                                         ▼
                          intelligence(Python): representation ──▶ temporal graph
                                         │                               │
                                         ▼                               ▼
                                   investigation ◀──── episodic memory   cross-merchant
                                         │                               discovery
                                         ▼
                              world model ──▶ decision intelligence
                                         │
                                         ▼
                               policy engine(Go) ──▶ (simulated) execution + audit
                                         │
                                         ▼
                                   API gateway ──▶ frontend / operators
```

Diagrams (component + sequence) are added here as each slice is implemented;
none are drawn ahead of the code they describe.

## Boundary rules

- The intelligence layer reads events and writes *findings* (hypotheses,
  predictions, recommendations) with evidence references and uncertainty. It
  never writes authoritative state and never executes actions.
- The policy engine is the only path to execution; every action is checked
  against permitted types, limits, consent, authorization, and human-approval
  requirements, and is audited.
- Simulator "hidden labels" are never exposed to any inference path; they exist
  only in a separate evaluation store.

## Local footprint

The M0–M3 system targets a 16 GB RAM laptop: compact datasets (100k events
first), small/CPU-friendly models, batch training, and Docker Compose for
Postgres + Redis. Larger experiments can move to cloud compute later.
