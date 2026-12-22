"""Hand-crafted behavioural features — the classical baseline (Baseline A/B/C).

These are the aggregate signals a conventional threshold/anomaly system watches:
event-type mix, failure/capture rates, error-code distribution, latency and
webhook-delay statistics, method mix, amount statistics. Implemented honestly and
never weakened — if these match the learned models, that is a reported finding
(EXPERIMENTAL_METHODOLOGY.md), not something to hide.

The "no learned representation" ablation (#1) uses exactly these features, so this
module defines both the baseline and the ablated system.
"""
from __future__ import annotations

import numpy as np

_TYPES = ("payment.initiated", "payment.authorized", "payment.captured",
          "settlement.posted", "payment.failed", "webhook.received")
_ERRORS = ("issuer_declined", "timeout", "insufficient_funds", "gateway_error", "risk_blocked")
_METHODS = ("upi", "card", "netbanking", "wallet")

FEATURE_NAMES: tuple[str, ...] = (
    "log_n_events",
    *(f"frac_type_{t.split('.')[-1]}" for t in _TYPES),
    "fail_rate", "capture_rate", "settle_rate",
    *(f"err_{e}" for e in _ERRORS),
    *(f"method_{m}" for m in _METHODS),
    "lat_mean_k", "lat_std_k", "lat_p95_k",
    "wh_delay_mean_k", "wh_present_rate",
    "amount_mean_log", "amount_std_log",
)
N_FEATURES = len(FEATURE_NAMES)


def segment_features(seg) -> np.ndarray:
    evs = seg.events
    n = len(evs)
    f = np.zeros(N_FEATURES, dtype=np.float64)
    i = 0
    f[i] = np.log1p(n); i += 1

    type_counts = {t: 0 for t in _TYPES}
    for ev in evs:
        if ev["type"] in type_counts:
            type_counts[ev["type"]] += 1
    for t in _TYPES:
        f[i] = type_counts[t] / n; i += 1

    initiated = max(1, type_counts["payment.initiated"])
    captured = type_counts["payment.captured"]
    f[i] = type_counts["payment.failed"] / initiated; i += 1   # fail_rate
    f[i] = captured / initiated; i += 1                         # capture_rate
    f[i] = type_counts["settlement.posted"] / max(1, captured); i += 1  # settle_rate

    fails = [ev for ev in evs if ev["type"] == "payment.failed"]
    err_counts = {e: 0 for e in _ERRORS}
    for ev in fails:
        e = ev.get("error") or ""
        if e in err_counts:
            err_counts[e] += 1
    nf = max(1, len(fails))
    for e in _ERRORS:
        f[i] = err_counts[e] / nf; i += 1

    method_counts = {m: 0 for m in _METHODS}
    for ev in evs:
        m = ev.get("method")
        if m in method_counts:
            method_counts[m] += 1
    for m in _METHODS:
        f[i] = method_counts[m] / n; i += 1

    lats = np.array([ev["latency_ms"] for ev in evs if ev.get("latency_ms") is not None], dtype=np.float64)
    if lats.size:
        f[i] = lats.mean() / 1000.0; f[i + 1] = lats.std() / 1000.0
        f[i + 2] = np.percentile(lats, 95) / 1000.0
    i += 3

    whd = np.array([ev["webhook_delay_ms"] for ev in evs if ev.get("webhook_delay_ms") is not None], dtype=np.float64)
    terminal = captured + type_counts["payment.failed"]
    webhooks = type_counts["webhook.received"]
    f[i] = (whd.mean() / 1000.0) if whd.size else 0.0; i += 1
    f[i] = webhooks / max(1, terminal); i += 1                  # wh_present_rate

    amts = np.array([ev.get("amount_minor", 0) for ev in evs], dtype=np.float64)
    logamts = np.log1p(np.clip(amts, 0, None))
    f[i] = logamts.mean(); f[i + 1] = logamts.std(); i += 2
    assert i == N_FEATURES, (i, N_FEATURES)
    return f


def feature_matrix(segments) -> np.ndarray:
    if not segments:
        return np.zeros((0, N_FEATURES), dtype=np.float64)
    return np.vstack([segment_features(s) for s in segments])
