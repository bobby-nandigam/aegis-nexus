// Package event defines the raw ingest wire format and the canonical, privacy-
// minimized payment event that the rest of AEGIS Nexus consumes.
//
// Raw events are provider-shaped (exact amounts, free-form fields). Normalization
// (see normalize.go) converts a RawEvent into a CanonicalEvent, which is the ONLY
// shape stored and modelled. Normalization is where data minimization happens:
// exact amounts become coarse buckets and any field not on the canonical allow-
// list is dropped. See docs/architecture/EVENT_SCHEMA.md.
package event

import "time"

// EventType is the normalized lifecycle/event category.
type EventType string

const (
	TypePaymentInitiated  EventType = "payment.initiated"
	TypePaymentAuthorized EventType = "payment.authorized"
	TypePaymentCaptured   EventType = "payment.captured"
	TypePaymentFailed     EventType = "payment.failed"
	TypePaymentExpired    EventType = "payment.expired"
	TypeRefundCreated     EventType = "refund.created"
	TypeSettlementPosted  EventType = "settlement.posted"
	TypeWebhookReceived   EventType = "webhook.received"
)

// ValidEventTypes is the closed set accepted after normalization.
var ValidEventTypes = map[EventType]bool{
	TypePaymentInitiated: true, TypePaymentAuthorized: true, TypePaymentCaptured: true,
	TypePaymentFailed: true, TypePaymentExpired: true, TypeRefundCreated: true,
	TypeSettlementPosted: true, TypeWebhookReceived: true,
}

// PaymentMethod is the normalized instrument class.
type PaymentMethod string

const (
	MethodUPI        PaymentMethod = "upi"
	MethodCard       PaymentMethod = "card"
	MethodNetbanking PaymentMethod = "netbanking"
	MethodWallet     PaymentMethod = "wallet"
)

var ValidMethods = map[PaymentMethod]bool{
	MethodUPI: true, MethodCard: true, MethodNetbanking: true, MethodWallet: true,
}

// Status is the normalized payment lifecycle state.
type Status string

const (
	StatusInitiated  Status = "INITIATED"
	StatusAuthorized Status = "AUTHORIZED"
	StatusCaptured   Status = "CAPTURED"
	StatusSettled    Status = "SETTLED"
	StatusFailed     Status = "FAILED"
	StatusExpired    Status = "EXPIRED"
	StatusRefunded   Status = "REFUNDED"
)

var ValidStatuses = map[Status]bool{
	StatusInitiated: true, StatusAuthorized: true, StatusCaptured: true, StatusSettled: true,
	StatusFailed: true, StatusExpired: true, StatusRefunded: true,
}

// RawEvent is the provider-shaped wire format accepted at the ingest boundary.
// It may contain an exact amount; it must NEVER contain credentials or PII, and
// the normalizer additionally strips anything not mapped onto CanonicalEvent.
type RawEvent struct {
	EventID       string    `json:"id"`
	TenantID      string    `json:"tenant"`
	MerchantID    string    `json:"merchant"`
	Type          string    `json:"type"`
	Method        string    `json:"method"`
	IssuerID      string    `json:"issuer,omitempty"`
	ProcessorID   string    `json:"processor,omitempty"`
	AmountMinor   int64     `json:"amount_minor"` // exact amount in minor units (e.g. paise)
	Currency      string    `json:"currency"`
	Status        string    `json:"status"`
	PrevStatus    string    `json:"prev_status,omitempty"`
	OccurredAt    time.Time `json:"ts"`
	LatencyMS     *int      `json:"latency_ms,omitempty"`
	RetryCount    int       `json:"retry,omitempty"`
	ErrorCode     string    `json:"error,omitempty"`
	WebhookDelay  *int      `json:"webhook_delay_ms,omitempty"`
	Dependency    string    `json:"dependency,omitempty"`
	Seq           int64     `json:"seq"`
}

// CanonicalEvent is the privacy-minimized event stored and modelled. No exact
// amount, no PII: amount is bucketed; identifiers are treated as opaque
// pseudonyms produced upstream by the simulator/normalizer.
type CanonicalEvent struct {
	EventID      string        `json:"event_id"`
	TenantID     string        `json:"tenant_id"`
	MerchantID   string        `json:"merchant_id"`
	Type         EventType     `json:"event_type"`
	Method       PaymentMethod `json:"payment_method"`
	IssuerID     string        `json:"issuer_id,omitempty"`
	ProcessorID  string        `json:"processor_id,omitempty"`
	AmountBucket string        `json:"amount_bucket"`
	Currency     string        `json:"currency"`
	Status       Status        `json:"status"`
	PrevStatus   Status        `json:"prev_status,omitempty"`
	OccurredAt   time.Time     `json:"occurred_at"`
	IngestedAt   time.Time     `json:"ingested_at"`
	LatencyMS    *int          `json:"processing_latency_ms,omitempty"`
	RetryCount   int           `json:"retry_count"`
	ErrorCode    string        `json:"error_code,omitempty"`
	WebhookDelay *int          `json:"webhook_delay_ms,omitempty"`
	Dependency   string        `json:"dependency_hint,omitempty"`
	Seq          int64         `json:"seq"`
}
