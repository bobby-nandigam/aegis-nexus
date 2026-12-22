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
            d = self.model.encoder.cfg.d_model
            return np.zeros((0, d), dtype=np.float64)
        ids = encode_ids(self.vocab, segments, self.max_len)
        self.model.eval()
        return self.model.embed(ids).cpu().numpy().astype(np.float64)
