"""Self-supervised training loops for the two M2 representation models.

No labels are used here — both objectives are purely self-supervised over the
event-token sequences. Seeds are fixed (seeding.py) so a given config + data
reproduce the same model.
"""
from __future__ import annotations

import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset

from .config import ModelConfig
from .models import ContrastiveModel, MaskedModel
from .seeding import torch_generator
from .tokenize import CLS, MASK, PAD, Vocab


def encode_ids(vocab: Vocab, segments, max_len: int) -> torch.Tensor:
    if not segments:
        return torch.zeros((0, max_len), dtype=torch.long)
    return torch.tensor([vocab.encode_segment(s, max_len) for s in segments], dtype=torch.long)


def _loader(ids: torch.Tensor, batch_size: int, seed: int, shuffle: bool = True) -> DataLoader:
    return DataLoader(
        TensorDataset(ids), batch_size=batch_size, shuffle=shuffle,
        generator=torch_generator(seed), drop_last=False,
    )


# --- masked-event prediction ------------------------------------------------

def _apply_mask(ids: torch.Tensor, vocab_size: int, mask_prob: float, rng: torch.Generator):
    """BERT masking. Returns (corrupted_ids, labels) with labels=-100 where unmasked."""
    labels = ids.clone()
    maskable = (ids != PAD) & (ids != CLS)
    probs = torch.rand(ids.shape, generator=rng)
    selected = maskable & (probs < mask_prob)
    labels[~selected] = -100

    corrupted = ids.clone()
    r = torch.rand(ids.shape, generator=rng)
    to_mask = selected & (r < 0.8)
    to_rand = selected & (r >= 0.8) & (r < 0.9)   # 10% random, 10% keep
    corrupted[to_mask] = MASK
    if to_rand.any():
        rand_tokens = torch.randint(4, vocab_size, ids.shape, generator=rng)
        corrupted[to_rand] = rand_tokens[to_rand]
    return corrupted, labels


def train_masked(vocab: Vocab, train_segments, cfg: ModelConfig, seed: int) -> MaskedModel:
    model = MaskedModel(vocab.size, cfg)
    ids = encode_ids(vocab, train_segments, cfg.max_len)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    loss_fn = nn.CrossEntropyLoss(ignore_index=-100)
    rng = torch_generator(seed + 101)
    model.train()
    for _ in range(cfg.epochs):
        for (batch,) in _loader(ids, cfg.batch_size, seed):
            corrupted, labels = _apply_mask(batch, vocab.size, cfg.mask_prob, rng)
            logits = model(corrupted)
            loss = loss_fn(logits.reshape(-1, vocab.size), labels.reshape(-1))
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model


# --- contrastive (NT-Xent) --------------------------------------------------

def _augment(ids: torch.Tensor, rng: torch.Generator, drop_prob: float = 0.15) -> torch.Tensor:
    """One stochastic view: random token→MASK corruption on non-special positions."""
    view = ids.clone()
    maskable = (ids != PAD) & (ids != CLS)
    r = torch.rand(ids.shape, generator=rng)
    sel = maskable & (r < drop_prob)
    view[sel] = MASK
    return view


def _nt_xent(z1: torch.Tensor, z2: torch.Tensor, temperature: float) -> torch.Tensor:
    """Standard SimCLR NT-Xent over a batch of positive pairs (z1[i] ~ z2[i])."""
    n = z1.size(0)
    z = torch.cat([z1, z2], dim=0)                      # (2n, d)
    sim = (z @ z.t()) / temperature                     # (2n, 2n)
    sim.fill_diagonal_(float("-inf"))
    targets = torch.arange(n)
    targets = torch.cat([targets + n, targets], dim=0)  # positive index for each row
    return nn.functional.cross_entropy(sim, targets)


def train_contrastive(vocab: Vocab, train_segments, cfg: ModelConfig, seed: int) -> ContrastiveModel:
    model = ContrastiveModel(vocab.size, cfg)
    ids = encode_ids(vocab, train_segments, cfg.max_len)
    opt = torch.optim.AdamW(model.parameters(), lr=cfg.lr, weight_decay=cfg.weight_decay)
    rng = torch_generator(seed + 202)
    model.train()
    for _ in range(cfg.epochs):
        for (batch,) in _loader(ids, cfg.batch_size, seed):
            if batch.size(0) < 2:
                continue
            z1 = model.project(_augment(batch, rng))
            z2 = model.project(_augment(batch, rng))
            loss = _nt_xent(z1, z2, cfg.temperature)
            opt.zero_grad(); loss.backward(); opt.step()
    model.eval()
    return model
