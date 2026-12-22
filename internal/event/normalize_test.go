package event

import (
	"errors"
	"testing"
	"time"
)

func validRaw() RawEvent {
	return RawEvent{
		EventID:     "evt_1",
		TenantID:    "t1",
		MerchantID:  "m1",
		Type:        "payment.captured",
		Method:      "upi",
		AmountMinor: 75000, // 750.00 -> 500_2k
		Currency:    "inr",
		Status:      "CAPTURED",
		PrevStatus:  "AUTHORIZED",
		OccurredAt:  time.Date(2026, 1, 2, 3, 4, 5, 0, time.UTC),
		Seq:         7,
	}
}

func TestNormalize_OK(t *testing.T) {
	c, err := Normalize(validRaw(), time.Unix(1000, 0))
	if err != nil {
		t.Fatalf("unexpected error: %v", err)
	}
	if c.AmountBucket != "500_2k" {
		t.Errorf("amount bucket = %q, want 500_2k", c.AmountBucket)
	}
	if c.Currency != "INR" {
		t.Errorf("currency = %q, want INR (uppercased)", c.Currency)
	}
	if c.OccurredAt.Location() != time.UTC {
		t.Errorf("occurred_at not in UTC")
	}
}

func TestAmountBucket_Boundaries(t *testing.T) {
	cases := []struct {
		minor int64
		want  string
	}{
		{0, "lt_100"}, {9999, "lt_100"}, {10000, "100_500"}, {49999, "100_500"},
		{50000, "500_2k"}, {199999, "500_2k"}, {200000, "2k_10k"}, {999999, "2k_10k"},
		{1000000, "10k_50k"}, {4999999, "10k_50k"}, {5000000, "gte_50k"}, {-1, "invalid"},
	}
	for _, tc := range cases {
		if got := amountBucket(tc.minor); got != tc.want {
			t.Errorf("amountBucket(%d) = %q, want %q", tc.minor, got, tc.want)
		}
	}
}

func TestNormalize_RejectsBadEnums(t *testing.T) {
	bad := []func(*RawEvent){
		func(r *RawEvent) { r.Type = "payment.unknown" },
		func(r *RawEvent) { r.Method = "crypto" },
		func(r *RawEvent) { r.Status = "WEIRD" },
		func(r *RawEvent) { r.PrevStatus = "NOPE" },
		func(r *RawEvent) { r.Currency = "rupees" },
		func(r *RawEvent) { r.EventID = "" },
		func(r *RawEvent) { r.TenantID = "" },
		func(r *RawEvent) { r.OccurredAt = time.Time{} },
		func(r *RawEvent) { r.RetryCount = -1 },
	}
	for i, mut := range bad {
		r := validRaw()
		mut(&r)
		if _, err := Normalize(r, time.Now()); !errors.Is(err, ErrInvalid) {
			t.Errorf("case %d: expected ErrInvalid, got %v", i, err)
		}
	}
}
