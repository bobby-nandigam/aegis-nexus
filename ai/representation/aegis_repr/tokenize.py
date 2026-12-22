"""Turn each event into a single behavioural token.

A token captures *what behaviour happened* — event type, status, normalized
error code, method, and bucketed latency / webhook-delay — and deliberately
NOT which issuer/processor/dependency/merchant it involved. Learning behaviour
rather than memorizing entity ids is what lets a representation generalize to
unseen incident families and, later (M3), surface genuinely shared incidents
across independent merchants instead of trivially matching a shared id token.

The vocabulary is built from the TRAIN split only; tokens unseen at eval time map
to <UNK>. Special ids: 0=PAD, 1=CLS, 2=MASK, 3=UNK.
"""
from __future__ import annotations

from dataclasses import dataclass

PAD, CLS, MASK, UNK = 0, 1, 2, 3
_N_SPECIAL = 4

_LAT_EDGES = (100, 500, 1500, 5000)       # ms
_WH_EDGES = (1000, 10000, 60000)          # ms


def _bucket(value, edges, na: str, prefix: str) -> str:
    if value is None:
        return na
    for i, e in enumerate(edges):
        if value < e:
            return f"{prefix}{i}"
    return f"{prefix}{len(edges)}"


def event_token_str(ev: dict) -> str:
    """Behavioural signature of a single event (no entity identities)."""
    latb = _bucket(ev.get("latency_ms"), _LAT_EDGES, "lat_na", "lat")
    whb = _bucket(ev.get("webhook_delay_ms"), _WH_EDGES, "wh_na", "wh")
    err = ev.get("error") or "noerr"
    return "|".join((ev["type"], ev["status"], err, ev["method"], latb, whb))


@dataclass(slots=True)
class Vocab:
    stoi: dict[str, int]

    @property
    def size(self) -> int:
        return _N_SPECIAL + len(self.stoi)

    @classmethod
    def build(cls, segments) -> "Vocab":
        seen: dict[str, int] = {}
        for seg in segments:
            for ev in seg.events:
                tok = event_token_str(ev)
                if tok not in seen:
                    seen[tok] = len(seen) + _N_SPECIAL
        return cls(stoi=seen)

    def encode_event(self, ev: dict) -> int:
        return self.stoi.get(event_token_str(ev), UNK)

    def encode_segment(self, seg, max_len: int) -> list[int]:
        """[CLS] + up to (max_len-1) event tokens, right-padded with PAD."""
        ids = [CLS]
        for ev in seg.events[: max_len - 1]:
            ids.append(self.encode_event(ev))
        if len(ids) < max_len:
            ids.extend([PAD] * (max_len - len(ids)))
        return ids
