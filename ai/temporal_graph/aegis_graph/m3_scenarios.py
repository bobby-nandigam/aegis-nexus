"""M3-local incident scenarios (M1 simulator stays frozen).

These build `aegis_sim` Incident objects targeted at specific merchants, so an
incident hits a KNOWN SUBSET of merchants rather than a fraction of everyone (the
per-attempt routing of M1's issuer/processor incidents spreads across all
merchants, which makes "which merchants share this" trivial — see
CROSS_MERCHANT_EVALUATION.md). Here:

  * systemic(effect) — every merchant in the subset gets the SAME effect profile
    and the SAME window ⇒ coherent signatures, a genuine shared incident.
  * storm            — each merchant gets a DIFFERENT effect profile but an
    overlapping window ⇒ co-timed yet signature-incoherent, with NO shared cause.
  * isolated         — one merchant regresses.

Only signature coherence separates systemic from storm; breadth and timing do not.
"""
from __future__ import annotations

from aegis_sim.scenarios import Incident  # noqa: E402 (bootstrap put it on path)

# Each effect points in a distinct behavioural-feature direction.
_EFFECTS = {
    "latency": dict(latency_mult=6.0, fail_rate_add=0.05),
    "failrate": dict(fail_rate_add=0.45),
    "webhook": dict(webhook_delay_add_ms=120_000, webhook_drop_add=0.35),
}
_EFFECT_ORDER = ("latency", "failrate", "webhook")


def _subset(net, rng, size):
    ids = [m.id for m in net.merchants]
    return rng.sample(ids, min(size, len(ids)))


def systemic(net, dur_s, rng, size, effect):
    w0, w1 = dur_s * 0.40, dur_s * 0.65
    eff = _EFFECTS[effect]
    incs = [
        Incident(id=f"sys-{effect}-{i}", kind=f"systemic_{effect}", start_s=w0, end_s=w1,
                 shared=True, root_cause=f"systemic {effect} incident", merchant=m, **eff)
        for i, m in enumerate(_subset(net, rng, size))
    ]
    return incs, True


def storm(net, dur_s, rng, size):
    """Co-timed but signature-incoherent: round-robin distinct effects + jitter."""
    incs = []
    for i, m in enumerate(_subset(net, rng, size)):
        effect = _EFFECT_ORDER[i % len(_EFFECT_ORDER)]
        eff = dict(_EFFECTS[effect])
        j = rng.uniform(-0.04, 0.04)
        incs.append(Incident(
            id=f"storm-{i}", kind="coincidental", start_s=dur_s * (0.42 + j),
            end_s=dur_s * (0.60 + j), shared=False,
            root_cause=f"independent regression on {m}", merchant=m, **eff))
    return incs, False


def isolated(net, dur_s, rng):
    m = rng.choice([mm.id for mm in net.merchants])
    return [Incident(id="iso", kind="merchant_regression", start_s=dur_s * 0.50,
                     end_s=dur_s * 0.68, shared=False,
                     root_cause=f"isolated regression on {m}", merchant=m,
                     fail_rate_add=0.50)], False
