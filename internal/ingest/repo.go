package ingest

import (
	"context"
	"errors"
	"fmt"

	"github.com/bobby-nandigam/aegis-nexus/internal/event"
	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgxpool"
)

// ErrNoTenant guards every read path: a query without a tenant is a bug, and the
// repository refuses it rather than risk returning cross-tenant rows.
var ErrNoTenant = errors.New("tenant_id is required for every read")

type Repo struct{ pool *pgxpool.Pool }

func NewRepo(pool *pgxpool.Pool) *Repo { return &Repo{pool: pool} }

var insertCols = []string{
	"event_id", "tenant_id", "merchant_id", "event_type", "payment_method",
	"issuer_id", "processor_id", "amount_bucket", "currency", "status",
	"prev_status", "occurred_at", "ingested_at", "processing_latency_ms",
	"retry_count", "error_code", "webhook_delay_ms", "dependency_hint", "seq",
}

func nullable(s string) any {
	if s == "" {
		return nil
	}
	return s
}

func row(e event.CanonicalEvent) []any {
	return []any{
		e.EventID, e.TenantID, e.MerchantID, string(e.Type), string(e.Method),
		nullable(e.IssuerID), nullable(e.ProcessorID), e.AmountBucket, e.Currency, string(e.Status),
		nullable(string(e.PrevStatus)), e.OccurredAt, e.IngestedAt, e.LatencyMS,
		e.RetryCount, nullable(e.ErrorCode), e.WebhookDelay, nullable(e.Dependency), e.Seq,
	}
}

// StoreBatch inserts canonical events idempotently. Events already present (by
// event_id), and duplicate event_ids within the batch, are skipped — never
// double-stored. Returns how many rows were newly inserted. The batch is
// de-duplicated in-process first so the count is deterministic.
func (r *Repo) StoreBatch(ctx context.Context, events []event.CanonicalEvent) (inserted int, err error) {
	if len(events) == 0 {
		return 0, nil
	}
	seen := make(map[string]struct{}, len(events))
	deduped := events[:0:0]
	for _, e := range events {
		if _, dup := seen[e.EventID]; dup {
			continue
		}
		seen[e.EventID] = struct{}{}
		deduped = append(deduped, e)
	}

	tx, err := r.pool.Begin(ctx)
	if err != nil {
		return 0, fmt.Errorf("begin: %w", err)
	}
	defer tx.Rollback(ctx) //nolint:errcheck // no-op after commit

	if _, err = tx.Exec(ctx,
		`CREATE TEMP TABLE events_in (LIKE events INCLUDING DEFAULTS) ON COMMIT DROP`,
	); err != nil {
		return 0, fmt.Errorf("create temp: %w", err)
	}

	src := make([][]any, len(deduped))
	for i, e := range deduped {
		src[i] = row(e)
	}
	if _, err = tx.CopyFrom(ctx, pgx.Identifier{"events_in"}, insertCols, pgx.CopyFromRows(src)); err != nil {
		return 0, fmt.Errorf("copy: %w", err)
	}

	tag, err := tx.Exec(ctx, fmt.Sprintf(
		`INSERT INTO events (%s) SELECT %s FROM events_in ON CONFLICT (event_id) DO NOTHING`,
		colList(), colList()))
	if err != nil {
		return 0, fmt.Errorf("insert-on-conflict: %w", err)
	}
	if err = tx.Commit(ctx); err != nil {
		return 0, fmt.Errorf("commit: %w", err)
	}
	return int(tag.RowsAffected()), nil
}

func colList() string {
	s := insertCols[0]
	for _, c := range insertCols[1:] {
		s += ", " + c
	}
	return s
}

// CountByTenant returns the number of stored events for one tenant.
func (r *Repo) CountByTenant(ctx context.Context, tenant string) (int64, error) {
	if tenant == "" {
		return 0, ErrNoTenant
	}
	var n int64
	err := r.pool.QueryRow(ctx, `SELECT count(*) FROM events WHERE tenant_id=$1`, tenant).Scan(&n)
	return n, err
}

const selectCols = `event_id, tenant_id, merchant_id, event_type, payment_method,
	issuer_id, processor_id, amount_bucket, currency, status, prev_status,
	occurred_at, ingested_at, processing_latency_ms, retry_count, error_code,
	webhook_delay_ms, dependency_hint, seq`

func scan(rows pgx.Rows) (event.CanonicalEvent, error) {
	var e event.CanonicalEvent
	var issuer, processor, prev, errCode, dep *string
	err := rows.Scan(
		&e.EventID, &e.TenantID, &e.MerchantID, &e.Type, &e.Method,
		&issuer, &processor, &e.AmountBucket, &e.Currency, &e.Status, &prev,
		&e.OccurredAt, &e.IngestedAt, &e.LatencyMS, &e.RetryCount, &errCode,
		&e.WebhookDelay, &dep, &e.Seq,
	)
	if err != nil {
		return e, err
	}
	if issuer != nil {
		e.IssuerID = *issuer
	}
	if processor != nil {
		e.ProcessorID = *processor
	}
	if prev != nil {
		e.PrevStatus = event.Status(*prev)
	}
	if errCode != nil {
		e.ErrorCode = *errCode
	}
	if dep != nil {
		e.Dependency = *dep
	}
	return e, nil
}

// ListByTenant returns up to limit events for a tenant, optionally filtered by
// merchant, ordered by event time. Always tenant-scoped.
func (r *Repo) ListByTenant(ctx context.Context, tenant, merchant string, limit int) ([]event.CanonicalEvent, error) {
	if tenant == "" {
		return nil, ErrNoTenant
	}
	if limit <= 0 || limit > 1000 {
		limit = 100
	}
	q := `SELECT ` + selectCols + ` FROM events WHERE tenant_id=$1`
	args := []any{tenant}
	if merchant != "" {
		q += ` AND merchant_id=$2`
		args = append(args, merchant)
	}
	q += fmt.Sprintf(` ORDER BY occurred_at, seq, id LIMIT %d`, limit)

	rows, err := r.pool.Query(ctx, q, args...)
	if err != nil {
		return nil, err
	}
	defer rows.Close()
	var out []event.CanonicalEvent
	for rows.Next() {
		e, err := scan(rows)
		if err != nil {
			return nil, err
		}
		out = append(out, e)
	}
	return out, rows.Err()
}

// Replay streams every event for one tenant in deterministic order, invoking fn
// for each. This is the ordered event feed downstream AI consumes. Tenant-scoped.
func (r *Repo) Replay(ctx context.Context, tenant string, fn func(event.CanonicalEvent) error) error {
	if tenant == "" {
		return ErrNoTenant
	}
	rows, err := r.pool.Query(ctx,
		`SELECT `+selectCols+` FROM events WHERE tenant_id=$1 ORDER BY occurred_at, seq, id`, tenant)
	if err != nil {
		return err
	}
	defer rows.Close()
	for rows.Next() {
		e, err := scan(rows)
		if err != nil {
			return err
		}
		if err := fn(e); err != nil {
			return err
		}
	}
	return rows.Err()
}
