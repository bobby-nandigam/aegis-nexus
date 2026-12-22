"""Shared test fixtures: build tiny synthetic events/segments without the sim."""
from __future__ import annotations

from aegis_repr.segment import Segment


def make_event(etype="payment.initiated", status="INITIATED", method="upi",
               error="", latency_ms=None, webhook_delay_ms=None, amount=50000,
               seq=1, ts="2026-01-01T00:00:00.000Z", merchant="m000"):
    ev = {
        "id": f"evt_{seq:010d}", "tenant": "tenant-00", "merchant": merchant,
        "type": etype, "method": method, "currency": "INR", "status": status,
        "ts": ts, "seq": seq, "amount_minor": amount,
    }
    if error:
        ev["error"] = error
    if latency_ms is not None:
        ev["latency_ms"] = latency_ms
    if webhook_delay_ms is not None:
        ev["webhook_delay_ms"] = webhook_delay_ms
    return ev


def make_segment(label="normal", n=20, failing=False, merchant="m000", run_kind="normal"):
    evs = []
    for i in range(n):
        if failing and i % 2 == 0:
            evs.append(make_event("payment.failed", "FAILED", error="timeout",
                                   latency_ms=8000, seq=i, merchant=merchant))
        else:
            evs.append(make_event("payment.captured", "CAPTURED",
                                   latency_ms=400, seq=i, merchant=merchant))
    return Segment(run_id="r", run_kind=run_kind, seed=0, merchant=merchant,
                   window_idx=0, t_start_s=0.0, t_end_s=7200.0, events=evs,
                   label=label, shared=None)
