# Dataset Specification — AEGIS Nexus (M1)

The dataset is produced by the seeded simulator in
`services/simulation-engine/` (standard-library Python, no dependencies). It is
fully reproducible: the same seed and configuration produce byte-identical
events.

## What is generated

- A synthetic payment **network**: configurable merchants (default 100), 8
  pseudonymous issuers, 4 processors, and 2 shared infrastructure dependencies
  (`dep-upi-switch`, `dep-core-rail`) that several processors rely on — so a
  dependency failure can affect many merchants at once (the cross-merchant case).
- Merchant traffic is **heavy-tailed** (Pareto weights): a few large merchants,
  many small ones, so downstream models must handle very uneven volumes.
- Realistic lifecycles: `initiated → authorized → captured → settled`, or
  `failed`, each with latencies, retries, webhook delivery (with a baseline
  missing-webhook rate and occasional **duplicate** webhooks that share an
  `event_id` — these exercise ingest idempotency).

## Event format

Events are emitted as newline-delimited JSON in the **RawEvent** wire format
(`schemas/events/raw_event.schema.json`). Ingestion normalizes them to
**CanonicalEvent** (`schemas/events/canonical_event.schema.json`): exact amounts
become coarse buckets, and only allow-listed fields survive. No credentials, no
PII, no incident labels ever appear in the event stream.

## Hidden ground-truth labels

Incident labels are written to a **separate** file (`--labels`), never mixed
into events. Each label records the incident id, kind, time window, affected
entities, the human-readable root cause, and crucially whether it is a genuinely
**shared** (cross-merchant, one root cause) incident or not. These labels are
used **only for evaluation** (M2+). No inference path receives them.

## Modes and scenarios

Modes: `normal` (no incidents), `known`/`unknown` (one named scenario),
`multiple` (overlapping incidents), `delayed` (delayed/dropped webhooks),
`adversarial` (two independent regressions overlapping in time but with **no**
shared cause — to test false-correlation rejection).

Scenarios (for known/unknown): `issuer_degradation`, `processor_latency`,
`merchant_checkout_regression`, `shared_dependency_failure`, `delayed_webhook`,
`multiple_overlapping`, `unrelated_correlated`.

## Reference run (measured, 2026-12-22)

`--events 100000 --merchants 100 --scenario shared_dependency_failure`, Python
3.15, Apple M-series:

- Generated **100,002 events at ~40,000 events/s**.
- Streamed through the Go ingest API: **99,538 inserted, 464 skipped, 0
  rejected**. The 464 skipped are the duplicate webhooks (same `event_id`) —
  idempotency working as designed.
- Re-ingesting the identical stream inserted **0** (all 100,002 skipped); DB
  count unchanged — end-to-end idempotency confirmed.
- Lifecycle distribution: webhook.received 23,252 · payment.initiated 23,184 ·
  captured 21,318 · authorized 21,318 · settlement.posted 8,293 · failed 2,173.

## Scaling to 1M

Pass `--events 1000000`. The generator streams to disk/API without holding the
dataset in memory, so RAM stays flat; only runtime scales roughly linearly.
