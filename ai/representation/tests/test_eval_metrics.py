import numpy as np

from aegis_repr.evaluate import aggregate, evaluate_embedding


def test_perfectly_separable_embeddings_score_high():
    # Two tight, well-separated clusters with matching labels.
    rng = np.random.default_rng(0)
    a = rng.normal(0, 0.01, (10, 4)) + np.array([5, 0, 0, 0])
    b = rng.normal(0, 0.01, (10, 4)) + np.array([-5, 0, 0, 0])
    X = np.vstack([a, b])
    labels = ["x"] * 10 + ["y"] * 10
    res = evaluate_embedding(X, labels, k=3, seed=0)
    assert res["ari"] > 0.9
    assert res["purity"] > 0.9
    assert res["precision_at_k"] > 0.9


def test_single_label_is_insufficient():
    X = np.random.default_rng(1).normal(size=(10, 4))
    res = evaluate_embedding(X, ["only"] * 10, k=3, seed=0)
    assert res["insufficient"] is True
    assert res["ari"] is None


def test_aggregate_reports_ci_across_seeds():
    per_seed = [
        {"ari": 0.5, "nmi": 0.5, "purity": 0.8, "precision_at_k": 0.7},
        {"ari": 0.6, "nmi": 0.55, "purity": 0.82, "precision_at_k": 0.72},
        {"ari": 0.55, "nmi": 0.52, "purity": 0.81, "precision_at_k": 0.71},
    ]
    agg = aggregate(per_seed, confidence=0.95)
    assert 0.5 <= agg["ari"]["mean"] <= 0.6
    assert agg["ari"]["ci_low"] < agg["ari"]["mean"] < agg["ari"]["ci_high"]
    assert agg["ari"]["n"] == 3


def test_aggregate_handles_insufficient():
    agg = aggregate([{"ari": None, "nmi": None, "purity": None, "precision_at_k": None}], 0.95)
    assert agg["ari"]["mean"] is None
