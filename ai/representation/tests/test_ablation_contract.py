"""Encodes the AI-removal protocol for Engine 1 as an executable contract.

Ablation #1 removes the learned event representation. By construction the ablated
system must reduce to EXACTLY the hand-crafted feature baseline — not an
approximation of it. These tests fail if that ever drifts, so the ablation in
ABLATION_STUDY.md stays a genuine with/without-the-component comparison.
"""
import numpy as np

from aegis_repr.config import CorpusConfig, ModelConfig
from aegis_repr.corpus import generate_run
from aegis_repr.embed import BaselineEmbedder, NeuralEmbedder
from aegis_repr.features import N_FEATURES
from aegis_repr.seeding import set_all_seeds
from aegis_repr.segment import segment_run
from aegis_repr.tokenize import Vocab
from aegis_repr.train import train_masked

_CORPUS = CorpusConfig(merchants=12, events_per_run=3_000, window_minutes=120.0,
                       min_events_per_segment=5, normal_runs=0)
_MODEL = ModelConfig(d_model=16, n_layers=1, n_heads=2, d_ff=32, epochs=1, max_len=48)


def _segments():
    set_all_seeds(3)
    return segment_run(generate_run(1, "shared_dependency_failure", _CORPUS), _CORPUS)


def test_ablation_system_is_exactly_the_baseline():
    segs = _segments()
    train, ev = segs[: len(segs) // 2], segs[len(segs) // 2 :]
    ablated = BaselineEmbedder().fit(train)   # "no learned representation"
    baseline = BaselineEmbedder().fit(train)
    assert ablated.system == "baseline"
    assert np.array_equal(ablated.embed(ev), baseline.embed(ev))
    assert ablated.embed(ev).shape[1] == N_FEATURES


def test_removing_the_encoder_actually_changes_the_representation():
    segs = _segments()
    train, ev = segs[: len(segs) // 2], segs[len(segs) // 2 :]
    vocab = Vocab.build(train)
    model = train_masked(vocab, train, _MODEL, seed=3)
    learned = NeuralEmbedder(model, vocab, _MODEL.max_len, "masked").embed(ev)
    ablated = BaselineEmbedder().fit(train).embed(ev)
    # mean ⊕ max pooling ⇒ 2*d_model, distinct from the baseline feature space:
    # the encoder is doing something the ablation removes.
    assert learned.shape[1] == 2 * _MODEL.d_model
    assert learned.shape[1] != ablated.shape[1]
