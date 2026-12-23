"""M5 configuration — every knob in one place, recorded into the reports.

Defaults are deliberately small so the full multi-seed experiment runs on a
16 GB CPU laptop in a few minutes. The two engines share the behavioural
channels defined here (indices into the M2 feature vector) so that the world
model forecasts, and the decision engine conditions on, the same signals.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from . import _bootstrap  # noqa: F401
from aegis_repr.features import FEATURE_NAMES

# The four stable behavioural channels (same dimensions M4's signature uses).
# "wh_drop" is encoded as the negative of webhook-present-rate so that "more
# drop" is a positive deviation, consistent across both engines.
CHANNELS = ("fail_rate", "lat_mean_k", "wh_delay_mean_k", "wh_present_rate")
CHANNEL_IDX = tuple(FEATURE_NAMES.index(c) for c in CHANNELS)

# Interventions the decision engine may recommend (policy-bounded set). "none"
# is the no-action control against which uplift is defined.
ACTIONS = ("none", "retry_backoff", "reroute", "throttle", "failover")
NON_NULL_ACTIONS = ACTIONS[1:]


# --- Engine 5: world model --------------------------------------------------

@dataclass(slots=True)
class ForecastConfig:
    merchants: int = 30
    events_per_run: int = 60_000
    duration_hours: float = 24.0
    window_minutes: float = 30.0          # 48 windows/merchant/day → real sequences
    min_events_per_segment: int = 8
    # Each seed builds this many runs; a fraction carry an incident (regime shift
    # the forecaster must track through), the rest are clean.
    runs_per_seed: int = 4
    incident_scenarios: tuple[str, ...] = ("processor_latency", "shared_dependency_failure")
    context: int = 4                      # windows of history fed to the predictor
    train_frac: float = 0.6               # temporal holdout: first frac of each series trains
    # Compact GRU world model.
    hidden: int = 24
    epochs: int = 40
    lr: float = 0.01
    weight_decay: float = 1e-4
    pi_coverage: float = 0.80             # nominal prediction-interval coverage


# --- Engine 6: counterfactual decision intelligence ------------------------

@dataclass(slots=True)
class InterventionConfig:
    """The data-generating process for interventions (documented in the report).

    Covariates X are real M1 behavioural signatures. Treatment effects, the
    confounded logging policy and the outcomes are generated here; the true
    effects are held out of estimation and used only for scoring.
    """
    merchants: int = 60
    events_per_run: int = 40_000
    duration_hours: float = 24.0
    window_minutes: float = 60.0
    min_events_per_segment: int = 10
    episodes_per_seed: int = 7            # incident runs → affected (merchant,window) episodes
    scenarios: tuple[str, ...] = ("issuer_degradation", "processor_latency",
                                   "shared_dependency_failure", "delayed_webhook")
    # Outcome noise, natural (no-action) recovery, intervention reliability.
    outcome_noise: float = 0.05
    base_recovery: float = 0.55           # natural recovery of a mild incident, before severity penalty
    severity_penalty: float = 0.5         # worse incidents recover less without action
    action_success_p: float = 0.80        # an applied action "works" this often (else zero effect)
    censor_frac: float = 0.15             # delayed outcomes: this fraction unobserved at horizon
    confound_temp: float = 0.7            # logging-policy softmax temperature (overlap/positivity)
    confound_strength: float = 2.2        # how strongly severity biases the logged action
    test_frac: float = 0.4                # held-out episodes for scoring (stratified by scenario)


@dataclass(slots=True)
class PolicyConfig:
    """Deterministic policy layer bounding the learned engine's recommendations."""
    min_uplift: float = 0.03              # don't act unless estimated uplift clears this
    max_aggressive_per_window: int = 3    # simulated rate limit on failover/reroute
    aggressive = ("reroute", "failover")
    # Safety allowlist: which actions are permitted for each incident kind. An
    # action the engine recommends but that is not allowed is replaced by "none".
    allow: dict = field(default_factory=lambda: {
        "issuer_degradation": ("none",),  # no infra action fixes an issuer outage
        "processor_latency": ("none", "retry_backoff", "reroute", "throttle"),
        "shared_dependency_failure": ("none", "reroute", "failover"),
        "delayed_webhook": ("none", "retry_backoff"),
    })


@dataclass(slots=True)
class EvalConfig:
    ci_confidence: float = 0.95
    sign_threshold: float = 0.03          # |true effect| above this is a "real" effect for sign scoring


@dataclass(slots=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = (1, 2, 3, 4, 5)
    forecast: ForecastConfig = field(default_factory=ForecastConfig)
    intervention: InterventionConfig = field(default_factory=InterventionConfig)
    policy: PolicyConfig = field(default_factory=PolicyConfig)
    eval: EvalConfig = field(default_factory=EvalConfig)

    def to_dict(self):
        return asdict(self)
