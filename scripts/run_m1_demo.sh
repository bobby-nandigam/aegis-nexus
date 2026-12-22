#!/usr/bin/env bash
# Reproducible M1 end-to-end demo: start the ingest API, generate a seeded
# synthetic payment network, stream it through ingestion, and verify counts +
# idempotency + replay. Requires: Go 1.26+, Python 3.11+, and a reachable
# Postgres (host or `docker compose up -d postgres`).
#
# Usage: scripts/run_m1_demo.sh [EVENTS]   (default 100000)
set -euo pipefail

EVENTS="${1:-100000}"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
export DATABASE_URL="${DATABASE_URL:-postgres://aegis:aegis@localhost:5432/aegis?sslmode=disable}"
export SERVICE_TOKEN="${SERVICE_TOKEN:-dev-service-token}"
export HTTP_ADDR="${HTTP_ADDR:-:8080}"
BASE="http://localhost${HTTP_ADDR}"

cd "$ROOT"
echo "==> building ingest-api"
BIN="$(mktemp -d)/ingest-api"
go build -o "$BIN" ./cmd/ingest-api

echo "==> starting ingest-api"
"$BIN" & API_PID=$!
trap 'kill "$API_PID" 2>/dev/null || true' EXIT
sleep 2
curl -fsS "$BASE/readyz" >/dev/null && echo "    ready"

echo "==> generating + ingesting $EVENTS events (seed 42, shared_dependency_failure)"
mkdir -p data
( cd services/simulation-engine && python3 -m aegis_sim.cli \
    --events "$EVENTS" --merchants 100 --mode known \
    --scenario shared_dependency_failure \
    --out "$ROOT/data/events.ndjson" --labels "$ROOT/data/labels.json" \
    --ingest-url "$BASE" --service-token "$SERVICE_TOKEN" --batch 2000 )

echo "==> stored count (tenant-00)"
curl -fsS "$BASE/v1/events/count" -H "X-Tenant-ID: tenant-00"; echo

echo "==> re-ingesting identical stream (expect inserted:0)"
( cd services/simulation-engine && python3 -m aegis_sim.cli \
    --events "$EVENTS" --merchants 100 --mode known \
    --scenario shared_dependency_failure \
    --ingest-url "$BASE" --service-token "$SERVICE_TOKEN" --batch 2000 ) 2>&1 | \
  grep -o '"inserted": [0-9]*' | head -1

echo "==> replay row count (tenant-00)"
go run ./cmd/replay -tenant tenant-00 2>/dev/null | wc -l

echo "==> done"
