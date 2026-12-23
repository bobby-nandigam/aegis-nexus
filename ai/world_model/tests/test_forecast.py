"""Engine 5 forecasting: dataset construction, determinism, and that every
system produces finite predictions (and the GRU a positive interval)."""
import numpy as np

from aegis_world import world_eval
from aegis_world.config import ForecastConfig
from aegis_world.forecast import build_forecasters, make_dataset


def _cfg():
    return ForecastConfig(merchants=20, events_per_run=15_000, runs_per_seed=2, epochs=6)


def test_dataset_shapes_and_split():
    ds = make_dataset(1, _cfg())
    assert ds.xtr.ndim == 3 and ds.xtr.shape[1:] == (_cfg().context, 4)
    assert len(ds.xte) > 0 and ds.yte.shape[1] == 4


def test_dataset_deterministic():
    a = make_dataset(2, _cfg())
    b = make_dataset(2, _cfg())
    assert np.allclose(a.ytr, b.ytr) and np.allclose(a.yte, b.yte)


def test_systems_predict_finite():
    ds = make_dataset(1, _cfg())
    for name, s in build_forecasters(_cfg()).items():
        s.fit(ds)
        res = world_eval.evaluate_system(s, ds, 0.8)
        assert res["rmse"] is not None and np.isfinite(res["rmse"])
        assert 0.0 <= res["coverage"] <= 1.0


def test_gru_interval_positive():
    ds = make_dataset(1, _cfg())
    from aegis_world.forecast import SeqGRU
    g = SeqGRU(_cfg()).fit(ds)
    sig = g.sigma(ds.xte)
    assert sig is not None and (sig > 0).all()
