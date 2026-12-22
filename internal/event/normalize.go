package event

import (
	"errors"
	"fmt"
	"strings"
	"time"
)

// ErrInvalid is returned when a raw event cannot be normalized into a valid
// canonical event. The ingest path rejects such events rather than guessing.
var ErrInvalid = errors.New("invalid event")

// amountBucket maps an exact minor-unit amount onto a coarse, privacy-preserving
// bucket. Exact amounts are never stored or modelled (data minimization). The
// boundaries are documented in docs/architecture/EVENT_SCHEMA.md and are stable
// so that bucket identity is reproducible across runs.
func amountBucket(minor int64) string {
	switch {
	case minor < 0:
		return "invalid"
	case minor < 10000: // < 100.00
		return "lt_100"
	case minor < 50000: // 100–500
		return "100_500"
	case minor < 200000: // 500–2k
		return "500_2k"
	case minor < 1000000: // 2k–10k
		return "2k_10k"
	case minor < 5000000: // 10k–50k
		return "10k_50k"
	default: // 50k+
		return "gte_50k"
	}
}

// Normalize converts a provider-shaped RawEvent into a validated CanonicalEvent.
// It enforces the closed enum sets, requires the mandatory fields, buckets the
// amount, and copies ONLY allow-listed fields — anything not represented on
// CanonicalEvent is dropped, so stray PII in a raw payload cannot survive.
func Normalize(r RawEvent, ingestedAt time.Time) (CanonicalEvent, error) {
	id := strings.TrimSpace(r.EventID)
	tenant := strings.TrimSpace(r.TenantID)
	merchant := strings.TrimSpace(r.MerchantID)
	if id == "" || tenant == "" || merchant == "" {
		return CanonicalEvent{}, fmt.Errorf("%w: missing id/tenant/merchant", ErrInvalid)
	}

	et := EventType(strings.TrimSpace(r.Type))
	if !ValidEventTypes[et] {
		return CanonicalEvent{}, fmt.Errorf("%w: unknown event_type %q", ErrInvalid, r.Type)
	}
	pm := PaymentMethod(strings.TrimSpace(r.Method))
	if !ValidMethods[pm] {
		return CanonicalEvent{}, fmt.Errorf("%w: unknown payment_method %q", ErrInvalid, r.Method)
	}
	st := Status(strings.TrimSpace(r.Status))
	if !ValidStatuses[st] {
		return CanonicalEvent{}, fmt.Errorf("%w: unknown status %q", ErrInvalid, r.Status)
	}
	var prev Status
	if r.PrevStatus != "" {
		prev = Status(strings.TrimSpace(r.PrevStatus))
		if !ValidStatuses[prev] {
			return CanonicalEvent{}, fmt.Errorf("%w: unknown prev_status %q", ErrInvalid, r.PrevStatus)
		}
	}
	if r.OccurredAt.IsZero() {
		return CanonicalEvent{}, fmt.Errorf("%w: missing ts", ErrInvalid)
	}
	cur := strings.ToUpper(strings.TrimSpace(r.Currency))
	if len(cur) != 3 {
		return CanonicalEvent{}, fmt.Errorf("%w: bad currency %q", ErrInvalid, r.Currency)
	}
	if r.RetryCount < 0 {
		return CanonicalEvent{}, fmt.Errorf("%w: negative retry", ErrInvalid)
	}

	return CanonicalEvent{
		EventID:      id,
		TenantID:     tenant,
		MerchantID:   merchant,
		Type:         et,
		Method:       pm,
		IssuerID:     strings.TrimSpace(r.IssuerID),
		ProcessorID:  strings.TrimSpace(r.ProcessorID),
		AmountBucket: amountBucket(r.AmountMinor),
		Currency:     cur,
		Status:       st,
		PrevStatus:   prev,
		OccurredAt:   r.OccurredAt.UTC(),
		IngestedAt:   ingestedAt.UTC(),
		LatencyMS:    r.LatencyMS,
		RetryCount:   r.RetryCount,
		ErrorCode:    strings.TrimSpace(r.ErrorCode),
		WebhookDelay: r.WebhookDelay,
		Dependency:   strings.TrimSpace(r.Dependency),
		Seq:          r.Seq,
	}, nil
}
