"""Engine 6 estimators + the deterministic policy layer."""
import numpy as np

from aegis_world import causal
from aegis_world.config import ACTIONS, InterventionConfig, PolicyConfig
from aegis_world.intervention_sim import generate_episodes
from aegis_world.policy import PolicyEngine, tracking_summary

_NONE = ACTIONS.index("none")


def _eps(seed=4):
    return generate_episodes(seed, InterventionConfig(merchants=30, events_per_run=12_000,
                                                      episodes_per_seed=4))


def test_estimators_fit_and_shape():
    eps = _eps()
    for name in ("naive", "s_learner", "t_learner", "dr_learner"):
        s = causal.build_systems(0)[name].fit(eps)
        c = s.cate(eps[0].x)
        assert c.shape == (len(ACTIONS),)
        assert abs(c[_NONE]) < 1e-9        # effect of 'none' vs 'none' is zero


def test_policy_respects_allowlist():
    eps = _eps()
    engine = PolicyEngine(PolicyConfig())
    # A system that always wants an aggressive action...
    forcing = causal.FixedPolicy("failover").fit(eps)
    decisions = engine.execute_batch(forcing, eps)
    for ep, d in zip(eps, decisions):
        allowed = PolicyConfig().allow.get(ep.scenario, ("none",))
        assert ACTIONS[d.executed] in allowed
        if ep.scenario == "issuer_degradation":
            assert d.executed == _NONE     # no infra action permitted for issuer outages


def test_rate_limit_binds():
    eps = _eps()
    engine = PolicyEngine(PolicyConfig(min_uplift=0.0, max_aggressive_per_window=1))
    forcing = causal.FixedPolicy("reroute").fit(eps)
    dec = engine.execute_batch(forcing, eps, enforce_rate_limit=True, group_size=10)
    agg_idx = {ACTIONS.index("reroute"), ACTIONS.index("failover")}
    # Within any window of 10, at most 1 aggressive action may execute.
    for start in range(0, len(dec), 10):
        chunk = dec[start:start + 10]
        assert sum(d.executed in agg_idx for d in chunk) <= 1


def test_tracking_summary():
    eps = _eps()
    engine = PolicyEngine(PolicyConfig())
    s = causal.build_systems(0)["dr_learner"].fit(eps)
    summ = tracking_summary(engine.execute_batch(s, eps))
    assert summ["episodes"] == len(eps)
    assert 0 <= summ["acted"] <= len(eps)
