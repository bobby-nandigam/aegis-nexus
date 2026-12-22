package ingest

import (
	"context"
	"time"

	"github.com/bobby-nandigam/aegis-nexus/internal/event"
)

// Service normalizes raw events and stores them idempotently.
type Service struct {
	repo *Repo
	now  func() time.Time
}

func NewService(repo *Repo) *Service {
	return &Service{repo: repo, now: time.Now}
}

// Result summarizes an ingest call.
type Result struct {
	Received int `json:"received"`
	Accepted int `json:"accepted"` // passed normalization
	Inserted int `json:"inserted"` // newly stored (idempotent: dups excluded)
	Rejected int `json:"rejected"` // failed normalization
	Skipped  int `json:"skipped"`  // accepted but already stored / in-batch dup
}

// RejectedEvent reports a raw event that failed normalization and why.
type RejectedEvent struct {
	Index  int    `json:"index"`
	Reason string `json:"reason"`
}

// Ingest normalizes a batch and stores the valid events. Invalid events are
// reported, never guessed at or silently dropped.
func (s *Service) Ingest(ctx context.Context, raws []event.RawEvent) (Result, []RejectedEvent, error) {
	ingestedAt := s.now()
	valid := make([]event.CanonicalEvent, 0, len(raws))
	var rejected []RejectedEvent
	for i, r := range raws {
		c, err := event.Normalize(r, ingestedAt)
		if err != nil {
			rejected = append(rejected, RejectedEvent{Index: i, Reason: err.Error()})
			continue
		}
		valid = append(valid, c)
	}
	inserted, err := s.repo.StoreBatch(ctx, valid)
	if err != nil {
		return Result{}, nil, err
	}
	res := Result{
		Received: len(raws),
		Accepted: len(valid),
		Inserted: inserted,
		Rejected: len(rejected),
		Skipped:  len(valid) - inserted,
	}
	return res, rejected, nil
}
