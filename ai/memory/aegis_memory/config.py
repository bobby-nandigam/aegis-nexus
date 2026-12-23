"""M6 configuration. Wraps an M4 investigation config (which also controls case
generation) and adds the episodic-memory and stream knobs. Defaults are small so
the full multi-seed experiment runs on a 16 GB CPU laptop in a minute or two.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from . import _bootstrap  # noqa: F401

from aegis_graph.config import CaseMix, CorpusConfig
from aegis_investigate.config import ExperimentConfig as InvestConfig


@dataclass(slots=True)
class MemoryConfig:
    k: int = 5                      # neighbours retrieved
    tau: float = 2.5               # max standardized distance for a usable neighbour
    memory_trust: float = 0.60     # min distance-weighted vote agreement to overturn the engine
    close_dist: float = 1.0        # nearest neighbour must be at least this close to overturn
    majority: float = 0.50         # agreement threshold for the plain vote (rollback probe)
    p_verify: float = 0.70         # a processed case is verified (→ usable label) this often
    calibration_cases: int = 30    # held-out pool to fit the distance scaler (never scored)


@dataclass(slots=True)
class SafetyConfig:
    """The contamination / rollback sub-experiment."""
    contamination_frac: float = 0.5   # fraction of UNVERIFIED cases a careless store would mislabel
    burst_multiple: float = 1.5       # wrong usable labels injected = this × the clean store size
    rollback_drop: float = 0.03       # verified-holdout accuracy drop that triggers a rollback


@dataclass(slots=True)
class EvalConfig:
    ci_confidence: float = 0.95
    segment_frac: float = 0.34        # "early" = first frac of the stream, "late" = last frac


@dataclass(slots=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = (1, 2, 3, 4, 5)
    # Case mix / corpus tuned for a longer stream with real recurrence.
    mix: CaseMix = field(default_factory=lambda: CaseMix(systemic_per_effect=8, storm=14, isolated=12))
    corpus: CorpusConfig = field(default_factory=lambda: CorpusConfig(
        merchants=50, events_per_run=30_000, window_minutes=180.0,
        systemic_size=10, storm_size=9))
    memory: MemoryConfig = field(default_factory=MemoryConfig)
    safety: SafetyConfig = field(default_factory=SafetyConfig)
    eval: EvalConfig = field(default_factory=EvalConfig)

    def invest(self) -> InvestConfig:
        """An M4 investigation config sharing this milestone's mix/corpus."""
        return InvestConfig(mix=self.mix, corpus=self.corpus)

    def to_dict(self):
        d = asdict(self)
        return d
