"""Experiment configuration — all knobs in one place, recorded into reports.

Defaults are deliberately small so the full multi-seed M2 experiment runs on a
16 GB CPU laptop in minutes. Every reported number names the config that
produced it (see report.py).
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any


# The single-incident scenario kinds M2 uses as "incident families". The
# "multiple"/"adversarial" scenarios are cross-merchant / false-correlation
# cases reserved for M3 and are intentionally not part of M2's core eval.
ALL_FAMILIES = (
    "issuer_degradation",
    "processor_latency",
    "merchant_checkout_regression",
    "shared_dependency_failure",
    "delayed_webhook",
)

# Families held OUT of self-supervised training, used only for the
# unseen-incident-family generalization eval.
DEFAULT_HELDOUT = ("processor_latency", "delayed_webhook")


@dataclass(slots=True)
class CorpusConfig:
    merchants: int = 40
    tenants: int = 1
    events_per_run: int = 20_000
    duration_hours: float = 24.0
    window_minutes: float = 120.0
    min_events_per_segment: int = 12  # drop sparse (merchant, window) cells
    normal_runs: int = 2              # background runs with no incident


@dataclass(slots=True)
class ModelConfig:
    max_len: int = 96      # events per segment sequence (truncate/pad)
    d_model: int = 64
    n_heads: int = 4
    n_layers: int = 2
    d_ff: int = 128
    dropout: float = 0.1
    # training
    epochs: int = 8
    batch_size: int = 64
    lr: float = 1e-3
    weight_decay: float = 1e-4
    mask_prob: float = 0.15          # masked-event objective
    proj_dim: int = 32               # contrastive projection head output
    temperature: float = 0.2         # NT-Xent temperature


@dataclass(slots=True)
class EvalConfig:
    knn_k: int = 5                   # retrieval precision@k
    ci_confidence: float = 0.95


@dataclass(slots=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = (1, 2, 3)
    heldout_families: tuple[str, ...] = DEFAULT_HELDOUT
    split: str = "family"            # "family" | "temporal"
    # 0.5 ⇒ the temporal cut lands mid-incident (incidents run ~0.30–0.75 of the
    # window), so both train and eval carry incident + normal behaviour.
    temporal_train_frac: float = 0.5
    corpus: CorpusConfig = field(default_factory=CorpusConfig)
    model: ModelConfig = field(default_factory=ModelConfig)
    eval: EvalConfig = field(default_factory=EvalConfig)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
