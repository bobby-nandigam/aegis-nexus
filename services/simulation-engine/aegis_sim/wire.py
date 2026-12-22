"""Raw ingest wire event. Must stay in sync with Go's event.RawEvent JSON tags.

Only infrastructure-behavioural fields are present. There are NO credentials, no
PII, and no incident labels — those live only in the separate ground-truth file.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import Optional


@dataclass(slots=True)
class RawEvent:
    id: str
    tenant: str
    merchant: str
    type: str
    method: str
    currency: str
    status: str
    ts: str  # RFC3339 UTC
    seq: int
    amount_minor: int = 0
    issuer: str = ""
    processor: str = ""
    prev_status: str = ""
    retry: int = 0
    error: str = ""
    dependency: str = ""
    latency_ms: Optional[int] = None
    webhook_delay_ms: Optional[int] = None

    def to_json_obj(self) -> dict:
        d = asdict(self)
        # Drop empty optionals so the wire form matches Go's omitempty encoding.
        for k in ("issuer", "processor", "prev_status", "error", "dependency"):
            if d[k] == "":
                del d[k]
        for k in ("latency_ms", "webhook_delay_ms"):
            if d[k] is None:
                del d[k]
        if d["retry"] == 0:
            del d["retry"]
        return d
