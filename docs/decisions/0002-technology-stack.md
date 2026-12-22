# ADR 0002 — Initial technology stack and deferred infrastructure

- **Status:** accepted (M0)
- **Date:** 2026-12-22

## Context

The master spec lists a large recommended stack (Go, Python, PyTorch, PyTorch
Geometric, FastAPI, Redpanda/Kafka, PostgreSQL, ClickHouse, Redis,
OpenTelemetry, Prometheus/Grafana, React/TS). Adopting all of it in M0 would
violate "evaluate whether each dependency is genuinely needed" and the 16 GB
local target.

## Decision

**Start with the minimum that proves capability, add the rest on demand:**

- **Now (M0–M1):** Go (core/ingestion/API/policy), Python + FastAPI + PyTorch
  (AI, from M2), PostgreSQL (source of truth), Redis (ephemeral/cache). Docker
  Compose for local Postgres + Redis.
- **Deferred, each gated by an ADR when a milestone needs it:**
  - **Redpanda/Kafka** — when ingestion→processing needs decoupled streaming/
    replay beyond an in-process queue + Postgres outbox.
  - **ClickHouse** — when analytical scans exceed what Postgres serves at scale;
    offline model training meanwhile uses columnar files (Parquet/DuckDB).
  - **PyTorch Geometric** — when graph models (M3) genuinely need it over a
    lighter implementation.
  - **OpenTelemetry / Prometheus / Grafana** — observability added with the
    distributed flows that need it.
  - **React/TS frontend** — M7.
- **Excluded unless a hard requirement appears:** Kubernetes, Neo4j, vLLM.

## Why necessary

Keeps the system runnable on a laptop, keeps iteration fast, and avoids
infrastructure that exists only on paper.

## Alternatives considered

Adopt the full stack now (rejected: cost, local footprint, premature); or go
even leaner, e.g. SQLite (rejected: Postgres is the realistic target and gives
proper concurrency/constraints the correctness model relies on).

## Trade-offs

Gain: fast start, low footprint, honest dependency list. Cost: some later
migrations (e.g. events → ClickHouse) when scale demands — accepted and planned.

## How tested

Each deferred component, when introduced, arrives with the slice that needs it
and its own tests; the "does Postgres suffice?" question is answered with
measured query performance at the M1/M3 data scale, not assumption.

## If it fails

If Postgres cannot meet analytical latency at target scale, ClickHouse is
introduced per this ADR's trigger; the event schema is already store-agnostic,
so the canonical events port over without model changes.
