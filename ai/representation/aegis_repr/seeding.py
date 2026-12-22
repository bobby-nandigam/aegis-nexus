"""Centralized, recorded seeding so every experiment is reproducible.

The methodology (EXPERIMENTAL_METHODOLOGY.md) requires fixed, recorded seeds and
deterministic behaviour. `set_all_seeds` seeds Python, NumPy and torch, and puts
torch into deterministic, single-threaded CPU mode so repeated runs match.
"""
from __future__ import annotations

import os
import random

import numpy as np
import torch


def set_all_seeds(seed: int) -> None:
    """Seed every RNG this package uses and force deterministic CPU execution."""
    os.environ["PYTHONHASHSEED"] = str(seed)
    random.seed(seed)
    np.random.seed(seed % (2**32 - 1))
    torch.manual_seed(seed)
    # CPU-only project (ADR 0002); keep it single-threaded so results are
    # bit-stable across machines rather than fast.
    torch.use_deterministic_algorithms(True, warn_only=True)
    torch.set_num_threads(1)


def torch_generator(seed: int) -> torch.Generator:
    """A seeded torch Generator for DataLoader shuffling / sampling."""
    g = torch.Generator()
    g.manual_seed(seed)
    return g
