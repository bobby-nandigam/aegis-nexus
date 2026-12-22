# Event Schema — AEGIS Nexus

This defines the **canonical payment event** — the single normalized shape every
downstream component consumes. The authoritative machine-readable schema lives in
`schemas/events/` (JSON Schema, added in M1); this document is the human
reference and the data-use policy. Field details may be refined in M1 and any
change recorded here.

## Design principles

- **Privacy-first features.** Only infrastructure-behavioural signals are stored
  for modelling. No raw credentials, PAN/card numbers, CVV, PIN, tokens, secrets,
  names, emails, phone numbers, or free-text with PII.
- **Pseudonymous identifiers.** Merchant/issuer/processor/customer are opaque,
  per-tenant-salted ids — not business identities.
- **Bucketed sensitive numerics.** Amounts are stored as buckets, not exact
  values, for modelling features.
- **Append-only + idempotent.** Each event has a stable `event_id`; re-delivery
  is deduplicated, never double-counted.

## Canonical event (conceptual)

| Field | Type | Notes |
| --- | --- | --- |
| `event_id` | string (uuid/ulid) | Globally unique; idempotency key. |
| `tenant_id` | string | Owning tenant; enforced on every read. |
| `merchant_id` | pseudonymous id | Salted per tenant. |
| `event_type` | enum | e.g. `payment.initiated`, `payment.authorized`, `payment.captured`, `payment.failed`, `refund.created`, `settlement.posted`, `webhook.received`. |
| `payment_method` | enum | e.g. `upi`, `card`, `netbanking`, `wallet`. |
| `issuer_id` | pseudonymous id, nullable | Issuing bank when known. |
| `processor_id` | pseudonymous id, nullable | Processor/gateway path when known. |
| `amount_bucket` | enum | Coarse bucket, not exact amount. |
| `currency` | string | ISO 4217. |
| `status` | enum | Normalized lifecycle state. |
| `prev_status` | enum, nullable | For transition modelling. |
| `occurred_at` | timestamp (UTC) | Event time at source. |
| `ingested_at` | timestamp (UTC) | Intake time; `ingested_at - occurred_at` ⇒ delay. |
| `processing_latency_ms` | int, nullable | When applicable. |
| `retry_count` | int | Attempts so far. |
| `error_code` | enum/string, nullable | Normalized, non-PII failure reason. |
| `webhook_delay_ms` | int, nullable | For delayed/missing webhook signals. |
| `dependency_hint` | pseudonymous id, nullable | Declared infra dependency, when available. |
| `seq` | int | Per-(merchant,method) ordering within a session/window. |

## Explicitly excluded (never stored for modelling)

Raw card/UPI VPAs, PAN, CVV, PIN, OTPs, cryptograms, auth tokens, API keys,
customer PII, exact amounts as model features, and any provider secret.

## Lifecycle states (normalized)

`INITIATED → {AUTHORIZED → CAPTURED → SETTLED} | FAILED | EXPIRED`, with
`REFUNDED` reachable from `CAPTURED/SETTLED`. Exact transition table and
validators land in M1 alongside the simulator and ingestion.

## Simulator vs real

The simulator emits events in exactly this schema. Hidden ground-truth incident
labels are **not** part of the event — they are written to a separate evaluation
store and never reach any inference path.
