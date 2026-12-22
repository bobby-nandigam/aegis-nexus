"""Uniform embedding interface across the compared systems.

Every system maps a list of segments to a (n, d) embedding matrix:

  * BaselineEmbedder — standardized hand-crafted features. This is ALSO the
    ablation-#1 system ("no learned representation"): removing the learned
    encoder must, by construction, reduce the system to exactly this. The
    ablation contract test (tests/test_ablation_contract.py) enforces that.
  * NeuralEmbedder   — a trained encoder's [CLS] embedding.
"""
from __future__ import annotations

import numpy as np
import torch
from sklearn.preprocessing import StandardScaler

from .features import feature_matrix
from .surprise import segment_surprise_matrix
from .tokenize import Vocab
from .train import encode_ids


class BaselineEmbedder:
    system = "baseline"

    def __init__(self):
        self.scaler = StandardScaler()

    def fit(self, train_segments) -> "BaselineEmbedder":
        self.scaler.fit(feature_matrix(train_segments))
        return self

    def embed(self, segments) -> np.ndarray:
        if not segments:
            return np.zeros((0, self.scaler.n_features_in_), dtype=np.float64)
        return self.scaler.transform(feature_matrix(segments))


class NeuralEmbedder:
    def __init__(self, model, vocab: Vocab, max_len: int, system: str):
        self.model = model
        self.vocab = vocab
        self.max_len = max_len
        self.system = system

    @torch.no_grad()
    def embed(self, segments) -> np.ndarray:
        if not segments:
            return np.zeros((0, self.model.encoder.embed_dim), dtype=np.float64)
        ids = encode_ids(self.vocab, segments, self.max_len)
        self.model.eval()
        return self.model.embed(ids).cpu().numpy().astype(np.float64)


class SurpriseEmbedder:
    """Reconstruction-error signature of the trained masked model (anomaly-aware).

    Like the baseline, standardizes features on the train split — but the
    features are the learned model's per-segment surprise, so removing the model
    (ablation #1) leaves nothing and collapses to the baseline.
    """

    system = "masked_surprise"

    def __init__(self, model, vocab: Vocab, max_len: int):
        self.model = model
        self.vocab = vocab
        self.max_len = max_len
        self.scaler = StandardScaler()

    def fit(self, train_segments) -> "SurpriseEmbedder":
        self.scaler.fit(segment_surprise_matrix(self.model, self.vocab, train_segments, self.max_len))
        return self

    def embed(self, segments) -> np.ndarray:
        if not segments:
            return np.zeros((0, self.scaler.n_features_in_), dtype=np.float64)
        return self.scaler.transform(segment_surprise_matrix(self.model, self.vocab, segments, self.max_len))


class CombinedEmbedder:
    """Learned behavioural embedding ⊕ learned surprise signature, standardized.

    The encoder's mean⊕max hidden embedding tends to separate incident *type*;
    the surprise signature separates anomalous *from* normal. Concatenating them
    (representation ⊕ the model's own uncertainty — a standard readout) gives both.
    Still fully learned: remove the model and it collapses to the baseline.
    """

    system = "masked_combined"

    def __init__(self, model, vocab: Vocab, max_len: int):
        self.neural = NeuralEmbedder(model, vocab, max_len, "masked")
        self.surprise = SurpriseEmbedder(model, vocab, max_len)
        self.scaler = StandardScaler()

    def _raw(self, segments) -> np.ndarray:
        h = self.neural.embed(segments)
        s = segment_surprise_matrix(self.surprise.model, self.surprise.vocab, segments, self.surprise.max_len)
        return np.hstack([h, s])

    def fit(self, train_segments) -> "CombinedEmbedder":
        self.scaler.fit(self._raw(train_segments))
        return self

    def embed(self, segments) -> np.ndarray:
        if not segments:
            return np.zeros((0, self.scaler.n_features_in_), dtype=np.float64)
        return self.scaler.transform(self._raw(segments))
