"""Seeded synthetic payment network topology.

Builds merchants, issuers, processors and shared infrastructure dependencies with
stable pseudonymous ids. Traffic is intentionally uneven across merchants (a
heavy-tailed weight distribution) so the system must cope with very different
volumes. Routing is deterministic given the seed. Nothing here encodes incident
labels; incidents are applied separately in scenarios.py.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

METHODS = ["upi", "card", "netbanking", "wallet"]
CURRENCY = "INR"

# Normalized error codes (non-PII) used on failures.
ERRORS = ["issuer_declined", "timeout", "insufficient_funds", "gateway_error", "risk_blocked"]


@dataclass(slots=True)
class Merchant:
    id: str
    tenant: str
    weight: float                 # relative traffic share
    method_mix: list[float]       # probability over METHODS
    amount_center: int            # center of amount distribution (minor units)
    base_success: float           # baseline success probability


@dataclass(slots=True)
class Network:
    merchants: list[Merchant]
    issuers: list[str]
    processors: list[str]
    dependencies: dict[str, list[str]]      # dependency_id -> processors relying on it
    processor_dep: dict[str, str]           # processor -> its upstream dependency
    rng: random.Random = field(repr=False)

    def pick_merchant(self) -> Merchant:
        r = self.rng.random() * self._total_weight
        acc = 0.0
        for m in self.merchants:
            acc += m.weight
            if r <= acc:
                return m
        return self.merchants[-1]

    @property
    def _total_weight(self) -> float:
        return sum(m.weight for m in self.merchants)

    def pick_method(self, m: Merchant) -> str:
        r = self.rng.random()
        acc = 0.0
        for method, p in zip(METHODS, m.method_mix):
            acc += p
            if r <= acc:
                return method
        return METHODS[-1]

    def route(self, m: Merchant, method: str) -> tuple[str, str, str]:
        """Return (issuer, processor, dependency) for an attempt, deterministically."""
        issuer = self.rng.choice(self.issuers)
        processor = self.rng.choice(self.processors)
        dep = self.processor_dep[processor]
        return issuer, processor, dep


def build_network(seed: int, n_merchants: int, n_tenants: int) -> Network:
    rng = random.Random(seed)
    issuers = [f"iss{i}" for i in range(8)]
    processors = [f"proc{i}" for i in range(4)]
    # Two shared dependencies; processors split across them. A dependency failure
    # therefore affects several processors' merchants at once (the cross-merchant case).
    dependencies = {"dep-upi-switch": [], "dep-core-rail": []}
    processor_dep: dict[str, str] = {}
    for i, p in enumerate(processors):
        dep = "dep-upi-switch" if i % 2 == 0 else "dep-core-rail"
        dependencies[dep].append(p)
        processor_dep[p] = dep

    merchants: list[Merchant] = []
    for i in range(n_merchants):
        tenant = f"tenant-{i % n_tenants:02d}" if n_tenants > 1 else "tenant-00"
        # Heavy-tailed weight: a few large merchants, many small.
        weight = rng.paretovariate(1.5)
        mix = _dirichlet(rng, len(METHODS))
        merchants.append(
            Merchant(
                id=f"m{i:03d}",
                tenant=tenant,
                weight=weight,
                method_mix=mix,
                amount_center=rng.choice([15000, 50000, 120000, 300000, 800000]),
                base_success=rng.uniform(0.92, 0.985),
            )
        )
    return Network(
        merchants=merchants,
        issuers=issuers,
        processors=processors,
        dependencies=dependencies,
        processor_dep=processor_dep,
        rng=rng,
    )


def _dirichlet(rng: random.Random, k: int) -> list[float]:
    """A simple Dirichlet(1,...) sample via normalized exponentials — a valid
    probability vector over the k payment methods."""
    xs = [rng.expovariate(1.0) for _ in range(k)]
    s = sum(xs)
    return [x / s for x in xs]
