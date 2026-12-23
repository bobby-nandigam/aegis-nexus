"""Engine 6 data-generating process: policy-bounded interventions with KNOWN,
held-out treatment effects, confounded logging, failed interventions and
delayed (censored) outcomes.

Honesty contract
----------------
* **Covariates are real.** Each episode is one genuinely incident-affected
  (merchant, window) from the frozen M1 simulator; its context `x` is the M2
  behavioural signature plus the incident kind — all observable in practice.
* **Effects are explicit and documented.** `true_cate(x, a)` is the *expected*
  improvement of action `a` over no action, as a transparent function of the
  incident kind and severity. It is the estimand; it is never shown to an
  estimator and is used only for scoring (like M1's hidden incident labels).
* **Confounding is through observed covariates.** The logging policy pushes
  *severe* incidents toward aggressive actions, and severe incidents recover
  less on their own — so the naive "recovered-after-we-acted" contrast is
  biased. The confounder (severity) is part of `x`, so the bias is *correctable*
  by adjustment. We claim nothing about hidden/unobserved confounding.
* **Positivity holds.** The logging policy is a softmax, so every action has
  non-zero probability in every stratum.
* **Failed interventions & delayed outcomes are modelled.** An applied action
  only "works" with probability `action_success_p`; a fraction of outcomes are
  censored (unobserved at the decision horizon).
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from aegis_repr.features import feature_matrix
from aegis_repr.segment import segment_run

from .config import ACTIONS, CHANNEL_IDX, InterventionConfig
from .simrun import build_run, repr_corpus

# Per-unit effect coefficients: expected failure-recovery improvement of each
# action, before the severity scaling and the Bernoulli success draw. Entries
# absent from a kind's dict are 0.0 (the action does nothing for that cause).
# `fn` entries depend on a normalized channel (continuous heterogeneity).
_EFFECTS: dict[str, dict[str, object]] = {
    # An issuer-side outage: no infrastructure action fixes it. Correct move: none.
    "issuer_degradation": {},
    "processor_latency": {
        "reroute": ("lat", 0.50, 0.30),     # base 0.50 + 0.30 * normalized latency
        "retry_backoff": ("const", 0.30, 0.0),
        "throttle": ("lat", 0.10, 0.20),
        "failover": ("const", 0.10, 0.0),
    },
    "shared_dependency_failure": {
        "failover": ("const", 0.65, 0.0),
        "reroute": ("const", 0.45, 0.0),
        "retry_backoff": ("const", 0.05, 0.0),
    },
    "delayed_webhook": {
        "retry_backoff": ("whd", 0.45, 0.30),
        "reroute": ("const", 0.05, 0.0),
    },
}
# Logging-policy affinity: operators tend to reach for the "right" action, but
# also act aggressively under severity (the confound). Keyed by action.
_AFFINITY: dict[str, dict[str, float]] = {
    "issuer_degradation": {"none": 0.6},
    "processor_latency": {"reroute": 1.0, "retry_backoff": 0.5},
    "shared_dependency_failure": {"failover": 1.0, "reroute": 0.6},
    "delayed_webhook": {"retry_backoff": 1.0},
}
_AGGRESSIVE = {"reroute", "failover"}


@dataclass(slots=True)
class Episode:
    scenario: str
    x: np.ndarray            # observable context given to estimators
    sev: float               # severity in [0,1] (also inside x)
    y_none: float            # expected outcome under no action (held out)
    true_cate: np.ndarray    # expected effect of each ACTION vs none (held out, index-aligned to ACTIONS)
    a_obs: int               # logged action index (confounded)
    y_obs: float | None      # observed outcome under a_obs, or None if censored
    propensity: np.ndarray   # logging P(a|x) over ACTIONS (ground truth, for reference only)


def _norm_channels(raw: np.ndarray) -> np.ndarray:
    """Min-max normalize each channel to [0,1] across the episode pool."""
    lo = raw.min(axis=0)
    span = np.maximum(raw.max(axis=0) - lo, 1e-9)
    return (raw - lo) / span


def _effect_coeff(scenario: str, action: str, nchan: dict[str, float]) -> float:
    spec = _EFFECTS.get(scenario, {}).get(action)
    if spec is None:
        return 0.0
    mode, base, slope = spec
    if mode == "const":
        return base
    return base + slope * nchan[mode]


def generate_episodes(seed: int, cfg: InterventionConfig) -> list[Episode]:
    rng = np.random.default_rng(seed)
    corpus = repr_corpus(merchants=cfg.merchants, events=cfg.events_per_run,
                         duration_hours=cfg.duration_hours,
                         window_minutes=cfg.window_minutes,
                         min_events_per_segment=cfg.min_events_per_segment)

    # 1) Collect genuinely incident-affected segments across several runs.
    raw_rows: list[tuple[str, np.ndarray]] = []   # (scenario, 4-channel raw)
    for e in range(cfg.episodes_per_seed):
        scenario = cfg.scenarios[e % len(cfg.scenarios)]
        run = build_run(run_id=f"iv-s{seed}-{e}", seed=seed * 100_003 + e * 17,
                        merchants=cfg.merchants, events=cfg.events_per_run,
                        duration_hours=cfg.duration_hours, scenario=scenario)
        segs = segment_run(run, corpus)
        if not segs:
            continue
        feats = feature_matrix(segs)
        chan = feats[:, list(CHANNEL_IDX)].copy()
        chan[:, 3] = -chan[:, 3]   # webhook-present-rate → "drop" direction
        for i, s in enumerate(segs):
            if s.label == scenario:   # affected window only
                raw_rows.append((scenario, chan[i]))

    if not raw_rows:
        return []
    scenarios = [r[0] for r in raw_rows]
    raw = np.vstack([r[1] for r in raw_rows])
    nrm = _norm_channels(raw)   # normalized channels in [0,1]: [fail, lat, whd, whdrop]

    # 2) Severity, effects, confounded assignment, outcomes.
    episodes: list[Episode] = []
    kinds = sorted(set(cfg.scenarios))
    for i, scenario in enumerate(scenarios):
        nfail, nlat, nwhd, nwhdrop = nrm[i]
        nchan = {"fail": nfail, "lat": nlat, "whd": max(nwhd, nwhdrop)}
        sev = float(np.clip(0.6 * nfail + 0.4 * nlat, 0.0, 1.0))
        sev_scale = 0.3 + 0.7 * sev

        # True expected CATE per action (index-aligned to ACTIONS; none == 0).
        cate = np.zeros(len(ACTIONS))
        for j, a in enumerate(ACTIONS):
            if a == "none":
                continue
            coeff = _effect_coeff(scenario, a, nchan) * sev_scale
            cate[j] = coeff * cfg.action_success_p   # expectation over the success Bernoulli

        y_none = float(np.clip(cfg.base_recovery - cfg.severity_penalty * sev, 0.02, 0.98))

        # Confounded logging policy P(a|x): affinity + severity→aggression bias.
        logits = np.zeros(len(ACTIONS))
        aff = _AFFINITY.get(scenario, {})
        for j, a in enumerate(ACTIONS):
            logits[j] = aff.get(a, 0.0)
            if a in _AGGRESSIVE:
                logits[j] += cfg.confound_strength * sev
        logits[ACTIONS.index("none")] += 0.3   # a standing chance of doing nothing
        p = np.exp(logits / cfg.confound_temp)
        p = p / p.sum()
        a_obs = int(rng.choice(len(ACTIONS), p=p))

        # Observed outcome under the logged action: realized success + noise.
        a_name = ACTIONS[a_obs]
        realized_coeff = _effect_coeff(scenario, a_name, nchan) * sev_scale
        succ = rng.random() < cfg.action_success_p if a_name != "none" else False
        y = y_none + (realized_coeff if succ else 0.0) + rng.normal(0.0, cfg.outcome_noise)
        y_obs: float | None = float(np.clip(y, 0.0, 1.0))
        if rng.random() < cfg.censor_frac:    # delayed outcome, unobserved at horizon
            y_obs = None

        # Observable context for estimators: normalized channels + severity +
        # one-hot incident kind. No hidden effect or propensity is included.
        onehot = np.array([1.0 if scenario == k else 0.0 for k in kinds])
        x = np.concatenate([nrm[i], [sev], onehot])
        episodes.append(Episode(scenario=scenario, x=x, sev=sev, y_none=y_none,
                                true_cate=cate, a_obs=a_obs, y_obs=y_obs, propensity=p))
    return episodes


def context_dim(cfg: InterventionConfig) -> int:
    return 4 + 1 + len(set(cfg.scenarios))
