"""The event generator.

Produces a deterministic stream of raw payment events over a time window, with
normal behaviour perturbed by any active incidents. Emits events to a sink
callback (so 100k–1M events stream to disk without being held in memory) and
returns the list of hidden incident labels for the separate ground-truth file.

Determinism: all randomness comes from the network's seeded rng. Same seed +
same config ⇒ byte-identical event output.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Callable, Optional

from .network import Network, ERRORS
from .scenarios import Incident
from .wire import RawEvent

EPOCH = datetime(2026, 1, 1, 0, 0, 0, tzinfo=timezone.utc)  # fixed for reproducibility


@dataclass(slots=True)
class Config:
    seed: int = 42
    merchants: int = 100
    tenants: int = 1
    target_events: int = 100_000
    duration_s: float = 24 * 3600.0


def _rfc3339(t: datetime) -> str:
    return t.strftime("%Y-%m-%dT%H:%M:%S.") + f"{t.microsecond:06d}"[:3] + "Z"


def generate(
    net: Network,
    incidents: list[Incident],
    cfg: Config,
    sink: Callable[[RawEvent], None],
) -> list[Incident]:
    """Generate events into sink; return incidents with affected_merchants filled."""
    rng = net.rng
    emitted = 0
    seq_by_merchant: dict[str, int] = {}
    counter = 0
    affected: dict[str, set[str]] = {inc.id: set() for inc in incidents}

    # Attempts arrive spread across the window; we keep generating attempts until
    # the target event count is reached.
    while emitted < cfg.target_events:
        t_s = rng.random() * cfg.duration_s
        t0 = EPOCH + timedelta(seconds=t_s)
        m = net.pick_merchant()
        method = net.pick_method(m)
        issuer, processor, dep = net.route(m, method)

        # Resolve active incidents for this routing.
        fail_add = 0.0
        lat_mult = 1.0
        wh_delay_add = 0
        wh_drop_add = 0.0
        for inc in incidents:
            if inc.active(t_s) and inc.matches(
                issuer=issuer, processor=processor, merchant=m.id, dependency=dep
            ):
                fail_add += inc.fail_rate_add
                lat_mult *= inc.latency_mult
                wh_delay_add += inc.webhook_delay_add_ms
                wh_drop_add += inc.webhook_drop_add
                affected[inc.id].add(m.id)

        success_p = max(0.01, min(0.999, m.base_success - fail_add))
        amount = max(100, int(rng.gauss(m.amount_center, m.amount_center * 0.3)))
        seq = seq_by_merchant.get(m.id, 0)

        def emit(etype: str, status: str, prev: str, at: datetime,
                 latency: Optional[int] = None, err: str = "",
                 webhook_delay: Optional[int] = None, dup: bool = False) -> None:
            nonlocal emitted, counter, seq
            eid = f"evt_{counter:010d}"
            if not dup:
                counter += 1
            seq += 1
            sink(RawEvent(
                id=eid, tenant=m.tenant, merchant=m.id, type=etype, method=method,
                currency="INR", status=status, ts=_rfc3339(at), seq=seq,
                amount_minor=amount, issuer=issuer, processor=processor,
                prev_status=prev, error=err, dependency=dep,
                latency_ms=latency, webhook_delay_ms=webhook_delay,
            ))
            emitted += 1

        # Lifecycle ------------------------------------------------------------
        emit("payment.initiated", "INITIATED", "", t0)
        base_latency = {"upi": 400, "card": 900, "netbanking": 1500, "wallet": 350}[method]
        latency = int(rng.gauss(base_latency, base_latency * 0.4) * lat_mult)
        latency = max(10, latency)
        t_auth = t0 + timedelta(milliseconds=latency)

        if rng.random() < success_p:
            emit("payment.authorized", "AUTHORIZED", "INITIATED", t_auth, latency=latency)
            t_cap = t_auth + timedelta(milliseconds=int(rng.uniform(50, 300)))
            emit("payment.captured", "CAPTURED", "AUTHORIZED", t_cap, latency=latency)
            _maybe_webhook(rng, emit, "CAPTURED", t_cap, wh_delay_add, wh_drop_add)
            if rng.random() < 0.4:  # some settle within window
                t_set = t_cap + timedelta(minutes=int(rng.uniform(5, 120)))
                emit("settlement.posted", "SETTLED", "CAPTURED", t_set)
        else:
            err = rng.choice(ERRORS)
            t_fail = t_auth
            emit("payment.failed", "FAILED", "INITIATED", t_fail, latency=latency, err=err)
            _maybe_webhook(rng, emit, "FAILED", t_fail, wh_delay_add, wh_drop_add)

        seq_by_merchant[m.id] = seq

    for inc in incidents:
        inc.affected_merchants = sorted(affected[inc.id])
    return incidents


def _maybe_webhook(rng, emit, status: str, at: datetime, delay_add: int, drop_add: float) -> None:
    drop_p = 0.03 + drop_add  # small baseline missing-webhook rate + incident effect
    if rng.random() < drop_p:
        return  # missing webhook
    delay = int(rng.uniform(200, 4000)) + delay_add
    t_wh = at + timedelta(milliseconds=delay)
    # Occasionally the webhook is delivered twice (duplicate id) — tests idempotency.
    dup = rng.random() < 0.02
    emit("webhook.received", status, status, t_wh, webhook_delay=delay)
    if dup:
        emit("webhook.received", status, status, t_wh, webhook_delay=delay, dup=True)
