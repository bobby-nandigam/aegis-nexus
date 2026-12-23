# Deployment — AEGIS Nexus

_Last updated: 2026-12-23_

AEGIS Nexus is a **modular monolith** (ADR 0001): a Go core (ingestion,
normalization, policy, API, execution) and a Python intelligence layer (Engines
1–7), with Postgres as the source of truth and Redis for ephemeral state. The
learned engines are research components with their own reproducible experiments;
their execution and memory layers are **in-simulation** (no live money movement).

## Components & how to run

### Go core (ingestion + replay) — needs Postgres
```bash
# Postgres 18 (local or docker-compose); schema is embedded + migrated on start.
export DATABASE_URL=postgres://aegis:aegis@localhost:5432/aegis
go run ./cmd/ingest-api        # normalize → store (idempotent, tenant-scoped)
go run ./cmd/replay            # deterministic, tenant-scoped event feed
# Integration tests (idempotency, tenant isolation, replay order):
TEST_DATABASE_URL=postgres://aegis:aegis@localhost:5432/aegis_test go test ./...
```
Measured in M1: ~40k events/s ingest, re-ingest of 100,002 events inserts 0
(idempotent), no cross-tenant leakage. Docker daemon may be down locally; the
Homebrew Postgres path is the fallback.

### Python intelligence (Engines 1–7) — no services required
Each engine has its own uv virtualenv and a reproducible experiment:
```bash
# e.g. the world model + decision engine
cd ai/world_model && uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt \
  --extra-index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m aegis_world.cli --seeds 1 2 3 4 5 --write-docs
```
The same pattern applies to `ai/representation` (M2), `ai/temporal_graph` (M3),
`ai/investigation` (M4, no torch) and `ai/memory` (M6, no torch).

### Validation + console (M7)
```bash
cd experiments/validation && uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt \
  --extra-index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m aegis_validation.cli --all --write-docs   # e2e + benchmark + perf
# Console (reads the exported real outputs; no backend needed):
cd ../../frontend && npm install && npm run dev
```

## Security & tenant isolation
- Tenant-scoped reads enforced in the Go store and verified by integration tests
  (unknown tenant → 0 rows; no cross-tenant leakage).
- The learned engines operate on **pseudonymous behavioural signals only** — never
  entity/routing ids (enforced by M2's tokenization tests).
- Episodic memory never promotes an unverified agent conclusion to a label
  (contamination guard, enforced in `ai/memory/store.py` + tests).

## What is NOT production-ready
See `docs/LIMITATIONS.md` — the authoritative ledger. In short: no real payment
integration (Razorpay designed-for, not wired), execution/memory are simulated,
and the deferred infrastructure (Kafka/Redpanda, ClickHouse, Prometheus/Grafana)
is introduced only when a milestone's ADR needs it.
