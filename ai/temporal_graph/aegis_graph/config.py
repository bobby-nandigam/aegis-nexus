"""M3 experiment configuration.

A "case" is one simulator run with M3-LOCAL incidents (M1 stays frozen), chosen so
cross-merchant discovery is genuinely hard:

  * systemic   — a specific SUBSET of merchants hit by one cause with a COHERENT
                 signature (all the same effect). Ground truth: shared group = subset.
  * storm      — a similar-sized subset hit at the SAME time but with DIVERSE,
                 independent signatures (no shared cause). The false-correlation
                 trap: co-timed and broad, so count/correlation baselines flag it,
                 but it is NOT a shared incident.
  * isolated   — a single merchant regresses. Not shared.

Breadth and timing cannot separate systemic from storm — only signature
coherence can, which is the cross-merchant intelligence under test.
"""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

# Coherent systemic effect profiles (each points in a distinct feature direction).
SYSTEMIC_EFFECTS = ("latency", "failrate", "webhook")


@dataclass(slots=True)
class CaseMix:
    """How many cases of each type to generate per seed."""
    systemic_per_effect: int = 2     # × 3 effects = 6 systemic cases
    storm: int = 4
    isolated: int = 4


@dataclass(slots=True)
class CorpusConfig:
    merchants: int = 60
    events_per_run: int = 20_000
    duration_hours: float = 24.0
    window_minutes: float = 120.0
    min_events_per_segment: int = 10
    systemic_size: int = 10          # merchants in a systemic subset
    storm_size: int = 9              # merchants in a coincidental storm


@dataclass(slots=True)
class AnomalyConfig:
    # A (merchant, window) is "anomalous" if its standardized behavioural shift
    # from the merchant's own baseline exceeds this percentile of all shifts.
    anomaly_percentile: float = 85.0


@dataclass(slots=True)
class GraphConfig:
    sim_threshold: float = 0.3   # min cosine signature similarity to draw an edge
    min_community: int = 5       # declare a shared incident only for groups ≥ this


@dataclass(slots=True)
class GNNConfig:
    hidden: int = 32
    layers: int = 2
    epochs: int = 40
    lr: float = 1e-2
    weight_decay: float = 5e-4
    dropout: float = 0.1


@dataclass(slots=True)
class EvalConfig:
    ci_confidence: float = 0.95


@dataclass(slots=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = (1, 2, 3)
    mix: CaseMix = field(default_factory=CaseMix)
    corpus: CorpusConfig = field(default_factory=CorpusConfig)
    anomaly: AnomalyConfig = field(default_factory=AnomalyConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
    gnn: GNNConfig = field(default_factory=GNNConfig)
    eval: EvalConfig = field(default_factory=EvalConfig)

    def to_dict(self):
        return asdict(self)
