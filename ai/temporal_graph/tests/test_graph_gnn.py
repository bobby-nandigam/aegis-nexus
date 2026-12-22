import numpy as np
import torch

from aegis_graph.anomaly import AnomNode
from aegis_graph.config import GNNConfig, GraphConfig
from aegis_graph.graph import build_merchant_graph
from aegis_graph.gnn import normalize_adj, train_dgi


def _node(m, w, shift, score, anomalous):
    return AnomNode(merchant=m, window_idx=w, shift=np.array(shift, dtype=float),
                    score=score, anomalous=anomalous, gt_label="x")


def test_graph_edges_symmetric_and_coanomaly_only():
    # m0,m1 co-anomalous in window 0 with identical signatures → edge.
    # m2 anomalous in a DIFFERENT window → no edge to m0/m1.
    nodes = [
        _node("m0", 0, [1, 0], 2.0, True),
        _node("m1", 0, [1, 0], 2.0, True),
        _node("m2", 1, [1, 0], 2.0, True),
    ]
    gd = build_merchant_graph(nodes, GraphConfig(sim_threshold=0.3))
    assert gd.merchants == ["m0", "m1", "m2"]
    assert np.allclose(gd.A, gd.A.T)
    assert np.allclose(np.diag(gd.A), 0)
    assert gd.A[0, 1] > 0 and gd.A[0, 2] == 0 and gd.A[1, 2] == 0


def test_dissimilar_signatures_no_edge():
    nodes = [_node("m0", 0, [1, 0], 2.0, True), _node("m1", 0, [0, 1], 2.0, True)]
    gd = build_merchant_graph(nodes, GraphConfig(sim_threshold=0.3))
    assert gd.A[0, 1] == 0  # orthogonal signatures, cosine 0 < threshold


def test_normalize_adj_properties():
    A = np.array([[0, 1.0], [1.0, 0]])
    Ahat = normalize_adj(A).numpy()
    assert Ahat.shape == (2, 2)
    assert np.allclose(Ahat, Ahat.T)


def test_dgi_trains_and_embeds_deterministically():
    torch.manual_seed(0)
    X = torch.randn(6, 4)
    A = np.zeros((6, 6)); A[0, 1] = A[1, 0] = A[1, 2] = A[2, 1] = 1.0
    Ahat = normalize_adj(A)
    m1 = train_dgi([(X, Ahat)], in_dim=4, cfg=GNNConfig(epochs=3, hidden=8), seed=7)
    m2 = train_dgi([(X, Ahat)], in_dim=4, cfg=GNNConfig(epochs=3, hidden=8), seed=7)
    z1, z2 = m1.embed(X, Ahat), m2.embed(X, Ahat)
    assert z1.shape == (6, 8)
    assert np.allclose(z1, z2, atol=1e-6)
