"""The episodic store: contamination guard, correction, retrieval, rollback."""
import numpy as np
from sklearn.preprocessing import StandardScaler

from aegis_memory.store import EpisodicStore

_FEATS = np.array([[0.8, 5, 0.9, 0.0, 0.5],
                   [0.1, 1, 0.1, 1.0, 3.0],
                   [0.82, 6, 0.88, 0.0, 0.4]], dtype=float)


def _store(trust=False):
    scaler = StandardScaler().fit(np.repeat(_FEATS, 4, axis=0) + np.random.default_rng(0).normal(scale=0.1, size=(12, 5)))
    return EpisodicStore(scaler, trust_unverified=trust)


def test_contamination_guard_quarantines_unverified():
    s = _store(trust=False)
    s.add_unverified(_FEATS[0], "systemic_failrate")
    assert s.stats()["usable"] == 0
    assert s.vote(_FEATS[0], k=3, tau=10.0, majority=0.0) == (None, 0.0, 0)
    # A verified write is immediately usable.
    s.add_verified(_FEATS[0], "systemic_failrate")
    kind, _f, _n = s.vote(_FEATS[2], k=3, tau=10.0, majority=0.0)
    assert kind == "systemic_failrate"


def test_trust_unverified_mode_uses_agent_labels():
    s = _store(trust=True)
    s.add_unverified(_FEATS[0], "systemic_latency")
    assert s.stats()["usable"] == 1


def test_correction_overrides_label():
    s = _store(trust=False)
    ep = s.add_unverified(_FEATS[0], "coincidental")   # quarantined, wrong
    assert s.stats()["usable"] == 0
    s.correct(ep.id, "systemic_failrate")              # human fixes it → usable
    kind, _f, _n = s.vote(_FEATS[2], k=1, tau=10.0, majority=0.0)
    assert kind == "systemic_failrate" and s.stats()["corrected"] == 1


def test_tau_filters_distant_neighbours():
    s = _store(trust=False)
    s.add_verified(_FEATS[1], "merchant_regression")   # far from query _FEATS[0]
    assert s.retrieve(_FEATS[0], k=3, tau=0.01) == []


def test_snapshot_and_rollback():
    s = _store(trust=False)
    s.add_verified(_FEATS[0], "systemic_failrate")
    good = s.snapshot()
    s.add_verified(_FEATS[2], "coincidental")          # a bad/contaminating write
    assert s.stats()["usable"] == 2
    s.rollback_to(good)
    assert s.stats()["usable"] == 1 and s.version == good
