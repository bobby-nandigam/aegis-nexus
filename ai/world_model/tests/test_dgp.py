"""The interventional DGP is honest: deterministic, confounded (through an
observed covariate), positive (overlap), and encodes the 'nothing fixes an
issuer outage' case."""
import numpy as np

from aegis_world.config import ACTIONS, InterventionConfig
from aegis_world.intervention_sim import generate_episodes

_AGG = {ACTIONS.index("reroute"), ACTIONS.index("failover")}


def _quick_cfg():
    return InterventionConfig(merchants=30, events_per_run=12_000, episodes_per_seed=4)


def test_deterministic():
    a = generate_episodes(7, _quick_cfg())
    b = generate_episodes(7, _quick_cfg())
    assert len(a) == len(b) and len(a) > 0
    for ea, eb in zip(a, b):
        assert ea.a_obs == eb.a_obs
        assert np.allclose(ea.true_cate, eb.true_cate)
        assert abs(ea.y_none - eb.y_none) < 1e-12


def test_positivity():
    eps = generate_episodes(3, _quick_cfg())
    for e in eps:
        assert (e.propensity > 0).all()
        assert abs(e.propensity.sum() - 1.0) < 1e-9


def test_confounding_present():
    # Severe episodes should receive aggressive actions more often than mild ones.
    eps = generate_episodes(5, _quick_cfg())
    sev = np.array([e.sev for e in eps])
    agg = np.array([1.0 if e.a_obs in _AGG else 0.0 for e in eps])
    med = np.median(sev)
    hi, lo = agg[sev >= med], agg[sev < med]
    if len(hi) and len(lo):
        assert hi.mean() >= lo.mean()    # positive confounding by construction


def test_issuer_has_no_useful_action():
    eps = generate_episodes(9, _quick_cfg())
    issuer = [e for e in eps if e.scenario == "issuer_degradation"]
    assert issuer, "expected some issuer episodes"
    for e in issuer:
        assert float(np.abs(e.true_cate).max()) < 1e-9   # nothing helps → best action is none
