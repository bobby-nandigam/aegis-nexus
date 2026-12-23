"""Fast checks for the M7 validation harness: all engines import in one process,
the numpy sanitizer and the verdict logic are correct, and a cheap perf probe
runs. The full e2e/benchmark are exercised by the CLI, not in unit tests (they
re-run whole experiments)."""
import numpy as np

from aegis_validation import benchmark, perf
from aegis_validation.cli import _sanitize


def test_all_engines_importable():
    import aegis_repr, aegis_graph, aegis_investigate, aegis_world, aegis_memory  # noqa: F401
    assert True


def test_sanitize_numpy():
    o = {"a": np.float32(1.5), "b": [np.int64(2), np.bool_(True)], "c": np.array([1.0, 2.0])}
    s = _sanitize(o)
    assert s == {"a": 1.5, "b": [2, True], "c": [1.0, 2.0]}
    assert isinstance(s["a"], float) and isinstance(s["b"][0], int)


def test_verdict_direction():
    # higher-better: CI above 0 is a win; below 0 is worse.
    assert benchmark._verdict({"mean": 0.3, "ci_low": 0.1, "ci_high": 0.5, "n": 5}, False) == "CI-clear win"
    assert benchmark._verdict({"mean": -0.3, "ci_low": -0.5, "ci_high": -0.1, "n": 5}, False) == "CI-worse"
    assert benchmark._verdict({"mean": 0.1, "ci_low": -0.1, "ci_high": 0.3, "n": 5}, False) == "not CI-clear"
    # lower-better: CI below 0 is a win.
    assert benchmark._verdict({"mean": -0.2, "ci_low": -0.3, "ci_high": -0.1, "n": 5}, True) == "CI-clear win"


def test_perf_memory_probe():
    r = perf.memory_retrieval_latency(n_store=80, queries=50)
    assert r["queries"] == 50 and r["us_per_query"] > 0
