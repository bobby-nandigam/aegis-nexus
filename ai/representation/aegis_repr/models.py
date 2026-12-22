"""Compact event-sequence encoder and the two self-supervised heads.

One shared Transformer encoder produces a segment embedding (the [CLS] position).
Two self-supervised objectives are compared head-to-head (per the user's M2
decision):

  * MaskedModel      — BERT-style masked-event prediction.
  * ContrastiveModel — NT-Xent over two augmented views of a segment.

Kept deliberately small (ADR 0002: CPU-friendly, 16 GB target).
"""
from __future__ import annotations

import torch
import torch.nn as nn

from .config import ModelConfig
from .tokenize import CLS, PAD


class EventEncoder(nn.Module):
    def __init__(self, vocab_size: int, cfg: ModelConfig):
        super().__init__()
        self.cfg = cfg
        self.tok = nn.Embedding(vocab_size, cfg.d_model, padding_idx=PAD)
        self.pos = nn.Embedding(cfg.max_len, cfg.d_model)
        layer = nn.TransformerEncoderLayer(
            d_model=cfg.d_model, nhead=cfg.n_heads, dim_feedforward=cfg.d_ff,
            dropout=cfg.dropout, activation="gelu", batch_first=True, norm_first=True,
        )
        self.encoder = nn.TransformerEncoder(layer, num_layers=cfg.n_layers)
        self.norm = nn.LayerNorm(cfg.d_model)
        self.register_buffer("_pos_ids", torch.arange(cfg.max_len).unsqueeze(0), persistent=False)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        pad_mask = ids == PAD                                   # (B, L) True where padded
        h = self.tok(ids) + self.pos(self._pos_ids[:, : ids.size(1)])
        h = self.encoder(h, src_key_padding_mask=pad_mask)
        return self.norm(h)                                    # (B, L, d_model)

    @property
    def embed_dim(self) -> int:
        return 2 * self.cfg.d_model  # mean ⊕ max

    def embed(self, ids: torch.Tensor) -> torch.Tensor:
        """Anomaly-aware segment embedding = mean ⊕ max of event-token states.

        Over real event positions only (excluding PAD and the leading [CLS]).
        Mean captures typical behaviour; max surfaces the most-extreme token per
        dimension, so a sparse burst of anomalous events (a few high-latency or
        failed tokens) is amplified instead of averaged away — the failure mode
        that sank plain mean-pooling in the first M2 run.
        """
        h = self.forward(ids)                                  # (B, L, d_model)
        keep = ((ids != PAD) & (ids != CLS)).unsqueeze(-1)     # (B, L, 1)
        w = keep.to(h.dtype)
        count = w.sum(dim=1).clamp_min(1.0)
        mean = (h * w).sum(dim=1) / count
        masked_h = h.masked_fill(~keep, float("-inf"))
        mx = masked_h.max(dim=1).values
        mx = torch.nan_to_num(mx, neginf=0.0)                  # empty → 0
        return torch.cat([mean, mx], dim=-1)                   # (B, 2*d_model)


class MaskedModel(nn.Module):
    """Masked-event prediction: recover masked token ids."""

    def __init__(self, vocab_size: int, cfg: ModelConfig):
        super().__init__()
        self.encoder = EventEncoder(vocab_size, cfg)
        self.head = nn.Linear(cfg.d_model, vocab_size)

    def forward(self, ids: torch.Tensor) -> torch.Tensor:
        return self.head(self.encoder(ids))                    # (B, L, V)

    def embed(self, ids: torch.Tensor) -> torch.Tensor:
        return self.encoder.embed(ids)


class ContrastiveModel(nn.Module):
    """Contrastive encoder with a projection head used only for the loss."""

    def __init__(self, vocab_size: int, cfg: ModelConfig):
        super().__init__()
        self.encoder = EventEncoder(vocab_size, cfg)
        self.proj = nn.Sequential(
            nn.Linear(self.encoder.embed_dim, cfg.d_model), nn.GELU(),
            nn.Linear(cfg.d_model, cfg.proj_dim),
        )

    def project(self, ids: torch.Tensor) -> torch.Tensor:
        z = self.proj(self.encoder.embed(ids))
        return torch.nn.functional.normalize(z, dim=-1)

    def embed(self, ids: torch.Tensor) -> torch.Tensor:
        # Representation used downstream is the encoder embedding, not the
        # projection (standard SimCLR practice).
        return self.encoder.embed(ids)
