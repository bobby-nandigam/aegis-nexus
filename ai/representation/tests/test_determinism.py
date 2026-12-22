import numpy as np

from aegis_repr.config import CorpusConfig, ModelConfig
from aegis_repr.corpus import generate_run
from aegis_repr.embed import NeuralEmbedder
from aegis_repr.seeding import set_all_seeds
from aegis_repr.segment import segment_run
from aegis_repr.tokenize import Vocab
from aegis_repr.train import train_masked

_CORPUS = CorpusConfig(merchants=10, events_per_run=2_000, window_minutes=120.0,
                       min_events_per_segment=5, normal_runs=0)
_MODEL = ModelConfig(d_model=16, n_layers=1, n_heads=2, d_ff=32, epochs=1, max_len=48)


def test_simulator_run_is_seed_reproducible():
    a = generate_run(1, "issuer_degradation", _CORPUS)
    b = generate_run(1, "issuer_degradation", _CORPUS)
    assert len(a.events) == len(b.events)
    assert [e["id"] for e in a.events[:50]] == [e["id"] for e in b.events[:50]]


def _train_and_embed():
    set_all_seeds(7)
    run = generate_run(1, "issuer_degradation", _CORPUS)
    segs = segment_run(run, _CORPUS)
    vocab = Vocab.build(segs)
    model = train_masked(vocab, segs, _MODEL, seed=7)
    emb = NeuralEmbedder(model, vocab, _MODEL.max_len, "masked")
    return emb.embed(segs[:8])


def test_masked_training_is_reproducible():
    x1 = _train_and_embed()
    x2 = _train_and_embed()
    assert x1.shape == x2.shape
    assert np.allclose(x1, x2, atol=1e-6)
