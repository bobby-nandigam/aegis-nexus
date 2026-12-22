"""Reconstruction-error ("surprise") representation from the masked model.

A masked-event model is a density model over event sequences: once trained on
ordinary traffic, the true token at an anomalous position is *surprising* to it
(high -log P). Because surprise spikes on exactly the sparse anomalous events
that mean-pooling washed out, its per-segment signature is a genuinely
AI-native, anomaly-sensitive representation — it is produced by the learned
model's own likelihood, not by hand-crafted ratios.

Surprise is measured honestly: every event position is masked (so the model
never sees the token it must score) across K disjoint passes that together cover
all positions, giving each token ~(K-1)/K of its context.
"""
from __future__ import annotations

import numpy as np
import torch

from .features import _TYPES
from .models import MaskedModel
from .tokenize import CLS, MASK, PAD, Vocab

_TYPE_IDX = {t: i for i, t in enumerate(_TYPES)}
_HIGH_SURPRISE_NATS = 3.0  # ≈ P(true) < 0.05

# [mean, max, p90, std, frac_high] + per-type mean (6)
SURPRISE_FEATURE_NAMES = ("surp_mean", "surp_max", "surp_p90", "surp_std", "surp_frac_high",
                          *(f"surp_type_{t.split('.')[-1]}" for t in _TYPES))
N_SURPRISE_FEATURES = len(SURPRISE_FEATURE_NAMES)


def _encode_ids_and_types(vocab: Vocab, segments, max_len: int):
    ids = torch.full((len(segments), max_len), PAD, dtype=torch.long)
    types = torch.full((len(segments), max_len), -1, dtype=torch.long)
    for b, seg in enumerate(segments):
        ids[b, 0] = CLS
        for j, ev in enumerate(seg.events[: max_len - 1]):
            ids[b, j + 1] = vocab.encode_event(ev)
            types[b, j + 1] = _TYPE_IDX.get(ev["type"], -1)
    return ids, types


@torch.no_grad()
def segment_surprise_matrix(model: MaskedModel, vocab: Vocab, segments, max_len: int,
                            k_passes: int = 4, chunk: int = 256) -> np.ndarray:
    if not segments:
        return np.zeros((0, N_SURPRISE_FEATURES), dtype=np.float64)
    model.eval()
    ids_all, types_all = _encode_ids_and_types(vocab, segments, max_len)
    pos = torch.arange(max_len)
    out = np.zeros((len(segments), N_SURPRISE_FEATURES), dtype=np.float64)

    for lo in range(0, len(segments), chunk):
        hi = min(lo + chunk, len(segments))
        ids = ids_all[lo:hi]
        types = types_all[lo:hi]
        maskable = (ids != PAD) & (ids != CLS)                 # (b, L)
        surp = torch.zeros_like(ids, dtype=torch.float64)
        filled = torch.zeros_like(ids, dtype=torch.bool)

        for j in range(k_passes):
            sel = maskable & (pos % k_passes == j)             # disjoint partition
            if not sel.any():
                continue
            corrupted = ids.clone()
            corrupted[sel] = MASK
            logits = model(corrupted)                          # (b, L, V)
            logp = torch.log_softmax(logits.double(), dim=-1)
            true_lp = logp.gather(-1, ids.unsqueeze(-1)).squeeze(-1)  # (b, L)
            s = -true_lp
            surp[sel] = s[sel]
            filled[sel] = True

        out[lo:hi] = _aggregate(surp, filled, types)
    return out


def _aggregate(surp: torch.Tensor, filled: torch.Tensor, types: torch.Tensor) -> np.ndarray:
    b = surp.size(0)
    feats = np.zeros((b, N_SURPRISE_FEATURES), dtype=np.float64)
    for i in range(b):
        m = filled[i]
        if not m.any():
            continue
        vals = surp[i][m]
        feats[i, 0] = vals.mean().item()
        feats[i, 1] = vals.max().item()
        feats[i, 2] = torch.quantile(vals, 0.9).item()
        feats[i, 3] = vals.std(unbiased=False).item()
        feats[i, 4] = (vals > _HIGH_SURPRISE_NATS).double().mean().item()
        ti = types[i]
        for t_idx in range(len(_TYPES)):
            tm = m & (ti == t_idx)
            if tm.any():
                feats[i, 5 + t_idx] = surp[i][tm].mean().item()
    return feats
