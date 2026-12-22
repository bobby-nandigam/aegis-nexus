# API Specification — AEGIS Nexus (M1)

The M1 service (`cmd/ingest-api`) exposes event ingestion and tenant-scoped
reads. Internal endpoints require a service token; operator reads require a
tenant context. This surface grows in later milestones (investigation,
prediction, decision, memory); only what exists now is documented here.

## Auth

- **Internal endpoints** (`/v1/ingest`): header `X-Service-Token: <token>`,
  compared in constant time. Fails closed if no token is configured.
- **Operator read endpoints** (`/v1/events*`): header `X-Tenant-ID: <tenant>`
  supplies the tenant context. Every read is scoped to that tenant; there is no
  endpoint that returns cross-tenant rows. (M-later replaces the header with a
  verified JWT claim; the enforcement point is unchanged.)

## Endpoints

### `GET /healthz`
Liveness. `200 {"status":"ok"}`.

### `GET /readyz`
Readiness, including a DB ping. `200 {"status":"ready"}` or `503`.

### `POST /v1/ingest`  *(internal)*
Ingest a batch of raw events. Body:
```json
{ "events": [ { "id": "...", "tenant": "...", "merchant": "...", "type": "payment.captured",
                "method": "upi", "amount_minor": 75000, "currency": "INR",
                "status": "CAPTURED", "ts": "2026-01-02T03:04:05Z", "seq": 7 } ] }
```
Each event must satisfy `schemas/events/raw_event.schema.json`. Unknown JSON
fields are rejected (guards against stray PII). Response:
```json
{ "result": { "received": N, "accepted": N, "inserted": N, "rejected": N, "skipped": N },
  "rejected": [ { "index": i, "reason": "..." } ] }
```
- **Idempotent:** re-delivering an event (same `id`) never double-stores it; it
  is counted in `skipped`. In-batch duplicates are also de-duplicated.
- Events failing normalization are reported in `rejected`, never guessed at.
- `401` without a valid service token; `400` on a malformed body.

### `GET /v1/events?merchant=<id>&limit=<n>`  *(operator, tenant-scoped)*
Returns up to `limit` (default 100, max 1000) canonical events for the
`X-Tenant-ID` tenant, ordered by event time. Optional `merchant` filter.
```json
{ "tenant": "...", "count": N, "events": [ { "event_id": "...", "amount_bucket": "500_2k", ... } ] }
```
`401` without a tenant context.

### `GET /v1/events/count`  *(operator, tenant-scoped)*
`{ "tenant": "...", "count": N }` — stored events for the tenant.

## Replay (CLI, not HTTP)

`cmd/replay -tenant <id> [-limit N]` streams a tenant's stored events as NDJSON
in deterministic order `(occurred_at, seq, id)`. Tenant-scoped; never emits
another tenant's events. This is the ordered feed downstream AI consumes in M2+.

## Razorpay (designed-for, not yet implemented)

A future `POST /v1/webhooks/razorpay` will verify an HMAC-SHA256 signature over
the raw body with timestamp freshness, then normalize into the same canonical
event. The simulator path above works with no external credentials.
