import numpy as np

from aegis_repr.features import FEATURE_NAMES, N_FEATURES, feature_matrix, segment_features
from helpers import make_segment


def test_feature_vector_shape_and_finiteness():
    f = segment_features(make_segment(failing=True))
    assert f.shape == (N_FEATURES,)
    assert len(FEATURE_NAMES) == N_FEATURES
    assert np.all(np.isfinite(f))


def test_fail_rate_reflects_failures():
    normal = segment_features(make_segment(failing=False))
    failing = segment_features(make_segment(failing=True))
    fr = FEATURE_NAMES.index("fail_rate")
    assert failing[fr] > normal[fr]


def test_feature_matrix_stacks():
    X = feature_matrix([make_segment(), make_segment(failing=True)])
    assert X.shape == (2, N_FEATURES)


def test_empty_matrix():
    assert feature_matrix([]).shape == (0, N_FEATURES)
