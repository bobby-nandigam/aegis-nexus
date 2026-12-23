"""Ablation contracts #4 and #5, enforced in code (the AI-removal protocol).

#4: removing the learned world model leaves persistence (no learned future state).
#5: removing the adaptive decision model leaves a fixed policy that neither looks
    at context nor learns from outcomes.
"""
import numpy as np

from aegis_world import causal, forecast


def test_ablation4_is_persistence():
    assert forecast.ABLATED_SYSTEM == "persistence"
    assert forecast.FULL_SYSTEM == "seq_gru"
    p = forecast.Persistence()
    x = np.random.default_rng(0).normal(size=(5, 4, 4))
    # The ablation makes no learned prediction: it copies the last observed window.
    assert np.allclose(p.predict(x), x[:, -1, :])
    assert p.sigma(x) is None            # no learned future-state → no model interval
    assert forecast.SeqGRU(forecast.ForecastConfig()).emits_interval is True


def test_ablation5_fixed_is_non_learning():
    assert causal.ABLATED_SYSTEM == "fixed"
    assert causal.FULL_SYSTEM == "dr_learner"
    fixed = causal.FixedPolicy("reroute")
    assert fixed.uses_context is False and fixed.uses_outcomes is False
    x = np.zeros(6)
    before = fixed.cate(x).copy()
    fixed.fit([])                        # fit must be a no-op for a non-learning policy
    assert np.allclose(fixed.cate(x), before)
    # The full system does learn from outcomes.
    assert causal.DRLearner().uses_outcomes is True


def test_random_is_non_learning():
    r = causal.RandomPolicy(seed=1)
    assert r.uses_context is False and r.uses_outcomes is False
