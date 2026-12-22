"""Incident scenarios and their hidden ground-truth labels.

An Incident perturbs normal behaviour for a target set over a time window. The
generator applies incidents to attempts; it NEVER writes incident identity into
the event stream. Each incident also produces a label record (its cause, window,
affected entities and whether it is a genuinely shared/cross-merchant incident),
written to a separate ground-truth file used only for evaluation.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Callable, Optional


@dataclass(slots=True)
class Incident:
    id: str
    kind: str                       # issuer_degradation, processor_latency, ...
    start_s: float                  # seconds from window start
    end_s: float
    shared: bool                    # True = one root cause spanning many merchants
    root_cause: str                 # human-readable ground truth
    # Targeting predicates (any that are set must all match for the incident to apply).
    issuer: Optional[str] = None
    processor: Optional[str] = None
    merchant: Optional[str] = None
    dependency: Optional[str] = None
    # Effects.
    fail_rate_add: float = 0.0      # additive failure probability
    latency_mult: float = 1.0       # multiplies processing latency
    webhook_delay_add_ms: int = 0   # added webhook delay
    webhook_drop_add: float = 0.0   # additive probability the webhook is missing
    affected_merchants: list[str] = field(default_factory=list)  # filled at generation

    def active(self, t_s: float) -> bool:
        return self.start_s <= t_s < self.end_s

    def matches(self, *, issuer: str, processor: str, merchant: str, dependency: str) -> bool:
        if self.issuer is not None and self.issuer != issuer:
            return False
        if self.processor is not None and self.processor != processor:
            return False
        if self.merchant is not None and self.merchant != merchant:
            return False
        if self.dependency is not None and self.dependency != dependency:
            return False
        return True

    def label(self) -> dict:
        d = asdict(self)
        # The label file is ground truth; keep all of it, including effects.
        return d


# --- Scenario catalogue -----------------------------------------------------
# Each builder returns a list of Incidents given the network + window length.
# Builders are deterministic; any randomness uses the network's seeded rng.

def issuer_degradation(net, dur_s: float) -> list[Incident]:
    iss = net.rng.choice(net.issuers)
    return [Incident(
        id="inc-issuer-degradation", kind="issuer_degradation",
        start_s=dur_s * 0.30, end_s=dur_s * 0.55, shared=True,
        root_cause=f"issuer {iss} authorization degraded",
        issuer=iss, fail_rate_add=0.45,
    )]


def processor_latency(net, dur_s: float) -> list[Incident]:
    proc = net.rng.choice(net.processors)
    return [Incident(
        id="inc-processor-latency", kind="processor_latency",
        start_s=dur_s * 0.40, end_s=dur_s * 0.65, shared=True,
        root_cause=f"processor {proc} latency spike",
        processor=proc, latency_mult=6.0, fail_rate_add=0.08,
    )]


def merchant_checkout_regression(net, dur_s: float) -> list[Incident]:
    m = net.rng.choice(net.merchants).id
    return [Incident(
        id="inc-merchant-regression", kind="merchant_checkout_regression",
        start_s=dur_s * 0.50, end_s=dur_s * 0.70, shared=False,
        root_cause=f"merchant {m} checkout regression (isolated)",
        merchant=m, fail_rate_add=0.60,
    )]


def shared_dependency_failure(net, dur_s: float) -> list[Incident]:
    dep = net.rng.choice(list(net.dependencies.keys()))
    return [Incident(
        id="inc-shared-dependency", kind="shared_dependency_failure",
        start_s=dur_s * 0.35, end_s=dur_s * 0.60, shared=True,
        root_cause=f"shared infra dependency {dep} partial outage",
        dependency=dep, fail_rate_add=0.35, latency_mult=3.0,
    )]


def delayed_webhook(net, dur_s: float) -> list[Incident]:
    proc = net.rng.choice(net.processors)
    return [Incident(
        id="inc-delayed-webhook", kind="delayed_webhook",
        start_s=dur_s * 0.45, end_s=dur_s * 0.75, shared=True,
        root_cause=f"webhook delivery delayed/dropped on processor {proc}",
        processor=proc, webhook_delay_add_ms=90_000, webhook_drop_add=0.30,
    )]


def multiple_overlapping(net, dur_s: float) -> list[Incident]:
    a = issuer_degradation(net, dur_s)[0]
    b = processor_latency(net, dur_s)[0]
    a.id, b.id = "inc-multi-a", "inc-multi-b"
    return [a, b]


def unrelated_correlated(net, dur_s: float) -> list[Incident]:
    # Two independent merchant regressions overlapping in time but with NO shared
    # cause. Ground truth: shared=False for both. Tests false-correlation rejection.
    ms = net.rng.sample([m.id for m in net.merchants], 2)
    out = []
    for i, m in enumerate(ms):
        out.append(Incident(
            id=f"inc-unrelated-{i}", kind="merchant_checkout_regression",
            start_s=dur_s * 0.40, end_s=dur_s * 0.62, shared=False,
            root_cause=f"merchant {m} independent regression (coincidental overlap)",
            merchant=m, fail_rate_add=0.55,
        ))
    return out


SCENARIOS: dict[str, Callable] = {
    "issuer_degradation": issuer_degradation,
    "processor_latency": processor_latency,
    "merchant_checkout_regression": merchant_checkout_regression,
    "shared_dependency_failure": shared_dependency_failure,
    "delayed_webhook": delayed_webhook,
    "multiple_overlapping": multiple_overlapping,
    "unrelated_correlated": unrelated_correlated,
}


def build_incidents(net, mode: str, scenario: Optional[str], dur_s: float) -> list[Incident]:
    """Resolve the requested mode/scenario into concrete incidents.

    modes: normal (none), known/unknown (one named scenario), multiple
    (overlapping), delayed (delayed webhook), adversarial (unrelated-correlated).
    """
    if mode == "normal":
        return []
    if mode == "multiple":
        return multiple_overlapping(net, dur_s)
    if mode == "delayed":
        return delayed_webhook(net, dur_s)
    if mode == "adversarial":
        return unrelated_correlated(net, dur_s)
    # known / unknown: a specific scenario (default shared_dependency_failure).
    name = scenario or "shared_dependency_failure"
    if name not in SCENARIOS:
        raise ValueError(f"unknown scenario {name!r}; options: {sorted(SCENARIOS)}")
    return SCENARIOS[name](net, dur_s)
