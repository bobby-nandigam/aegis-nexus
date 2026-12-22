import numpy as np

from aegis_repr.config import CorpusConfig, ModelConfig
from aegis_repr.corpus import generate_run
from aegis_repr.embed import SurpriseEmbedder
from aegis_repr.seeding import set_all_seeds
from aegis_repr.segment import segment_run
from aegis_repr.surprise import N_SURPRISE_FEATURES, segment_surprise_matrix
from aegis_repr.tokenize import Vocab
from aegis_repr.train import train_masked

_CORPUS = CorpusConfig(merchants=12, events_per_run=3_000, window_minutes=120.0,
                       min_events_per_segment=5, normal_runs=0)
_MODEL = ModelConfig(d_model=16, n_layers=1, n_heads=2, d_ff=32, epochs=2, max_len=48)


def _setup():
    set_all_seeds(5)
    segs = segment_run(generate_run(1, "shared_dependency_failure", _CORPUS), _CORPUS)
    vocab = Vocab.build(segs)
    model = train_masked(vocab, segs, _MODEL, seed=5)
    return model, vocab, segs


def test_surprise_matrix_shape_and_finite():
    model, vocab, segs = _setup()
    M = segment_surprise_matrix(model, vocab, segs, _MODEL.max_len)
    assert M.shape == (len(segs), N_SURPRISE_FEATURES)
    assert np.all(np.isfinite(M))
    assert np.all(M >= -1e-9)  # surprise (nats) is non-negative


def test_surprise_embedder_deterministic():
    model, vocab, segs = _setup()
    emb = SurpriseEmbedder(model, vocab, _MODEL.max_len).fit(segs)
    a, b = emb.embed(segs), emb.embed(segs)
    assert a.shape == (len(segs), N_SURPRISE_FEATURES)
    assert np.allclose(a, b)
