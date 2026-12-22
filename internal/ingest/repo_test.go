package ingest

import (
	"context"
	"os"
	"testing"
	"time"

	"github.com/bobby-nandigam/aegis-nexus/internal/event"
	"github.com/bobby-nandigam/aegis-nexus/internal/platform/db"
	"github.com/jackc/pgx/v5/pgxpool"
)

// testPool connects to TEST_DATABASE_URL, migrates, and truncates events so each
// test starts clean. Skips the whole file if TEST_DATABASE_URL is unset, so
// unit-only runs (no DB) stay green.
func testPool(t *testing.T) *pgxpool.Pool {
	t.Helper()
	url := os.Getenv("TEST_DATABASE_URL")
	if url == "" {
		t.Skip("TEST_DATABASE_URL not set; skipping DB integration test")
	}
	ctx := context.Background()
	pool, err := db.Connect(ctx, url)
	if err != nil {
		t.Fatalf("connect: %v", err)
	}
	if err := db.Migrate(ctx, pool); err != nil {
		t.Fatalf("migrate: %v", err)
	}
	if _, err := pool.Exec(ctx, `TRUNCATE events`); err != nil {
		t.Fatalf("truncate: %v", err)
	}
	t.Cleanup(pool.Close)
	return pool
}

func ev(id, tenant, merchant string, seq int64, at time.Time) event.CanonicalEvent {
	return event.CanonicalEvent{
		EventID: id, TenantID: tenant, MerchantID: merchant,
		Type: event.TypePaymentCaptured, Method: event.MethodUPI,
		AmountBucket: "500_2k", Currency: "INR", Status: event.StatusCaptured,
		OccurredAt: at, IngestedAt: at, Seq: seq,
	}
}

func TestStoreBatch_Idempotent(t *testing.T) {
	pool := testPool(t)
	repo := NewRepo(pool)
	ctx := context.Background()
	base := time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC)

	batch := []event.CanonicalEvent{
		ev("e1", "t1", "m1", 1, base),
		ev("e2", "t1", "m1", 2, base.Add(time.Second)),
		ev("e2", "t1", "m1", 2, base.Add(time.Second)), // in-batch duplicate
	}
	ins, err := repo.StoreBatch(ctx, batch)
	if err != nil {
		t.Fatalf("store: %v", err)
	}
	if ins != 2 {
		t.Fatalf("first insert = %d, want 2 (in-batch dup skipped)", ins)
	}
	// Re-deliver the same events: nothing new should be stored.
	ins, err = repo.StoreBatch(ctx, batch)
	if err != nil {
		t.Fatalf("store2: %v", err)
	}
	if ins != 0 {
		t.Fatalf("redelivery insert = %d, want 0 (idempotent)", ins)
	}
	n, _ := repo.CountByTenant(ctx, "t1")
	if n != 2 {
		t.Fatalf("count = %d, want 2", n)
	}
}

func TestTenantIsolation(t *testing.T) {
	pool := testPool(t)
	repo := NewRepo(pool)
	ctx := context.Background()
	base := time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC)

	_, err := repo.StoreBatch(ctx, []event.CanonicalEvent{
		ev("a1", "tenantA", "mA", 1, base),
		ev("a2", "tenantA", "mA", 2, base.Add(time.Second)),
		ev("b1", "tenantB", "mB", 1, base),
	})
	if err != nil {
		t.Fatalf("store: %v", err)
	}

	// tenantA sees only its own events.
	a, err := repo.ListByTenant(ctx, "tenantA", "", 100)
	if err != nil {
		t.Fatalf("list A: %v", err)
	}
	if len(a) != 2 {
		t.Fatalf("tenantA sees %d events, want 2", len(a))
	}
	for _, e := range a {
		if e.TenantID != "tenantA" {
			t.Fatalf("cross-tenant leak: tenantA query returned %s", e.TenantID)
		}
	}
	// tenantB sees only its own.
	b, _ := repo.ListByTenant(ctx, "tenantB", "", 100)
	if len(b) != 1 || b[0].TenantID != "tenantB" {
		t.Fatalf("tenantB isolation failed: %+v", b)
	}
	// Empty tenant is refused outright.
	if _, err := repo.ListByTenant(ctx, "", "", 100); err != ErrNoTenant {
		t.Fatalf("empty tenant read = %v, want ErrNoTenant", err)
	}
	if _, err := repo.CountByTenant(ctx, ""); err != ErrNoTenant {
		t.Fatalf("empty tenant count = %v, want ErrNoTenant", err)
	}
}

func TestReplay_OrderedAndScoped(t *testing.T) {
	pool := testPool(t)
	repo := NewRepo(pool)
	ctx := context.Background()
	base := time.Date(2026, 1, 1, 0, 0, 0, 0, time.UTC)

	// Insert out of order; replay must come back ordered by (occurred_at, seq).
	_, err := repo.StoreBatch(ctx, []event.CanonicalEvent{
		ev("c3", "t1", "m1", 3, base.Add(2*time.Second)),
		ev("c1", "t1", "m1", 1, base),
		ev("c2", "t1", "m1", 2, base.Add(time.Second)),
		ev("x1", "t2", "m9", 1, base), // other tenant, must not appear
	})
	if err != nil {
		t.Fatalf("store: %v", err)
	}

	var got []string
	if err := repo.Replay(ctx, "t1", func(e event.CanonicalEvent) error {
		got = append(got, e.EventID)
		return nil
	}); err != nil {
		t.Fatalf("replay: %v", err)
	}
	want := []string{"c1", "c2", "c3"}
	if len(got) != len(want) {
		t.Fatalf("replay returned %v, want %v", got, want)
	}
	for i := range want {
		if got[i] != want[i] {
			t.Fatalf("replay order = %v, want %v", got, want)
		}
	}
}
