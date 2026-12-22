// Command replay streams a single tenant's stored events, in deterministic
// order, as newline-delimited JSON on stdout. It is the ordered event feed that
// downstream AI consumers (M2+) read, and a way to verify stored data. It is
// strictly tenant-scoped: it never emits another tenant's events.
//
// Usage:
//
//	DATABASE_URL=... replay -tenant <tenant_id> [-limit N]
package main

import (
	"context"
	"encoding/json"
	"flag"
	"fmt"
	"os"

	"github.com/bobby-nandigam/aegis-nexus/internal/event"
	"github.com/bobby-nandigam/aegis-nexus/internal/ingest"
	"github.com/bobby-nandigam/aegis-nexus/internal/platform/config"
	"github.com/bobby-nandigam/aegis-nexus/internal/platform/db"
)

func main() {
	tenant := flag.String("tenant", "", "tenant_id to replay (required)")
	limit := flag.Int("limit", 0, "stop after N events (0 = all)")
	flag.Parse()
	if *tenant == "" {
		fmt.Fprintln(os.Stderr, "error: -tenant is required")
		os.Exit(2)
	}

	cfg, err := config.Load()
	if err != nil {
		fmt.Fprintln(os.Stderr, "config:", err)
		os.Exit(1)
	}
	ctx := context.Background()
	pool, err := db.Connect(ctx, cfg.DatabaseURL)
	if err != nil {
		fmt.Fprintln(os.Stderr, "db:", err)
		os.Exit(1)
	}
	defer pool.Close()

	repo := ingest.NewRepo(pool)
	enc := json.NewEncoder(os.Stdout)
	n := 0
	err = repo.Replay(ctx, *tenant, func(e event.CanonicalEvent) error {
		if *limit > 0 && n >= *limit {
			return nil
		}
		n++
		return enc.Encode(e)
	})
	if err != nil {
		fmt.Fprintln(os.Stderr, "replay:", err)
		os.Exit(1)
	}
	fmt.Fprintf(os.Stderr, "replayed %d events for tenant %s\n", n, *tenant)
}
