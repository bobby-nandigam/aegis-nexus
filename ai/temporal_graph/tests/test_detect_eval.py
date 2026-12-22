import numpy as np

from aegis_graph.detect import calibrate_tau, detect_groups
from aegis_graph.evaluate import aggregate, evaluate_system


def test_detect_finds_dense_block():
    # 4-merchant clique (shared) + 2 isolated nodes.
    merchants = [f"m{i}" for i in range(6)]
    S = np.zeros((6, 6))
    for i in range(4):
        for j in range(i + 1, 4):
            S[i, j] = S[j, i] = 0.9
    has, grp = detect_groups(S, merchants, tau=0.5, min_community=3)
    assert has and grp == frozenset({"m0", "m1", "m2", "m3"})


def test_detect_rejects_small_group():
    merchants = ["m0", "m1", "m2"]
    S = np.zeros((3, 3)); S[0, 1] = S[1, 0] = 0.9  # only a pair
    has, grp = detect_groups(S, merchants, tau=0.5, min_community=3)
    assert not has and grp == frozenset()


def test_calibrate_tau_separates_shared_from_not():
    # Train: one case with a strong 3-clique (shared=True), one with weak edges (False).
    m = [f"m{i}" for i in range(3)]
    strong = np.full((3, 3), 0.9); np.fill_diagonal(strong, 0)
    weak = np.full((3, 3), 0.2); np.fill_diagonal(weak, 0)
    tau = calibrate_tau([(strong, m), (weak, m)], [True, False], min_community=3)
    # A threshold between 0.2 and 0.9 should perfectly separate them.
    assert detect_groups(strong, m, tau, 3)[0]
    assert not detect_groups(weak, m, tau, 3)[0]


def test_evaluate_system_metrics():
    preds = [(True, frozenset({"a", "b", "c"}), "systemic"),
             (False, frozenset(), "isolated"),
             (True, frozenset({"x", "y"}), "storm")]
    truths = [(True, frozenset({"a", "b", "c", "d"}), "systemic"),
              (False, frozenset(), "isolated"),
              (False, frozenset(), "storm")]
    r = evaluate_system(preds, truths)
    assert r["precision"] == 0.5          # 1 tp, 1 fp
    assert r["recall"] == 1.0             # 1 tp, 0 fn
    assert 0.0 < r["group_jaccard"] <= 1.0
    assert r["false_correlation_rate"] == 1.0  # the 1 storm case was flagged


def test_aggregate_ci():
    per_seed = [{"precision": 0.8, "recall": 0.7, "f1": 0.74, "group_jaccard": 0.6, "false_correlation_rate": 0.1},
                {"precision": 0.9, "recall": 0.8, "f1": 0.84, "group_jaccard": 0.7, "false_correlation_rate": 0.0}]
    agg = aggregate(per_seed, 0.95)
    assert 0.8 <= agg["precision"]["mean"] <= 0.9
    assert agg["precision"]["n"] == 2
