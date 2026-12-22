-- AEGIS Nexus M1: canonical payment event store.
-- Append-only, idempotent (event_id unique), tenant-scoped.
-- No exact amounts, no credentials, no PII (see docs/architecture/EVENT_SCHEMA.md).

CREATE TABLE IF NOT EXISTS events (
    id                     BIGSERIAL PRIMARY KEY,
    event_id               TEXT        NOT NULL,
    tenant_id              TEXT        NOT NULL,
    merchant_id            TEXT        NOT NULL,
    event_type             TEXT        NOT NULL,
    payment_method         TEXT        NOT NULL,
    issuer_id              TEXT,
    processor_id           TEXT,
    amount_bucket          TEXT        NOT NULL,
    currency               CHAR(3)     NOT NULL,
    status                 TEXT        NOT NULL,
    prev_status            TEXT,
    occurred_at            TIMESTAMPTZ NOT NULL,
    ingested_at            TIMESTAMPTZ NOT NULL DEFAULT now(),
    processing_latency_ms  INTEGER,
    retry_count            INTEGER     NOT NULL DEFAULT 0,
    error_code             TEXT,
    webhook_delay_ms       INTEGER,
    dependency_hint        TEXT,
    seq                    BIGINT      NOT NULL DEFAULT 0,

    -- Idempotency: a re-delivered event (same event_id) is never double-stored.
    CONSTRAINT events_event_id_uniq UNIQUE (event_id),

    -- Integrity invariants (last line of defence against a buggy writer).
    CONSTRAINT events_retry_nonneg CHECK (retry_count >= 0),
    CONSTRAINT events_amount_bucket_nonempty CHECK (length(amount_bucket) > 0)
);

-- Tenant-scoped read paths. Every operator query filters by tenant_id first,
-- so these composite indexes keep reads tenant-local and ordered.
CREATE INDEX IF NOT EXISTS events_tenant_occurred_idx ON events (tenant_id, occurred_at, seq);
CREATE INDEX IF NOT EXISTS events_tenant_merchant_idx ON events (tenant_id, merchant_id, occurred_at);
