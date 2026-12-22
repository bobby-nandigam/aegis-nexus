"""M4 configuration. Reuses M3's case generation; defines M4's own focused
anomaly signature (M3's full-feature anomaly detector is too noisy at this
granularity — see build_nodes in signature.py)."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field

from aegis_graph.config import CaseMix, CorpusConfig, GraphConfig

# Root-cause taxonomy the investigator must choose among (or abstain).
HYPOTHESES = ("systemic_latency", "systemic_failrate", "systemic_webhook",
              "merchant_regression", "coincidental")
INSUFFICIENT = "insufficient_evidence"


@dataclass(slots=True)
class SignatureConfig:
    sigma_threshold: float = 4.5     # a window is anomalous if max |z| over the 4 dims exceeds this


@dataclass(slots=True)
class ReasonerConfig:
    # Fixed expert-system constants, chosen from the scenario design (one vs ~ten
    # affected merchants, coherent vs diverse signatures) on development seeds —
    # not re-fit per seed. The single-pass baseline is trained per seed instead.
    min_confidence: float = 0.40     # below this → "insufficient evidence"
    abstain_margin: float = 0.12     # top-2 closer than this → "insufficient evidence"
    breadth_systemic: float = 0.16   # ≥ this fraction anomalous ⇒ "broad"
    breadth_isolated: float = 0.14   # ≤ this ⇒ "single/few merchant"
    coherence_shared: float = 0.45   # signature agreement ≥ this ⇒ coherent (shared)


@dataclass(slots=True)
class EvalConfig:
    ci_confidence: float = 0.95
    calibration_bins: int = 5


@dataclass(slots=True)
class ExperimentConfig:
    seeds: tuple[int, ...] = (1, 2, 3, 4, 5)
    mix: CaseMix = field(default_factory=lambda: CaseMix(systemic_per_effect=3, storm=4, isolated=4))
    corpus: CorpusConfig = field(default_factory=lambda: CorpusConfig(
        merchants=50, events_per_run=40_000, window_minutes=180.0,
        systemic_size=10, storm_size=9))
    signature: SignatureConfig = field(default_factory=SignatureConfig)
    graph: GraphConfig = field(default_factory=GraphConfig)
    reasoner: ReasonerConfig = field(default_factory=ReasonerConfig)
    eval: EvalConfig = field(default_factory=EvalConfig)

    def to_dict(self):
        return asdict(self)


def ground_truth(case) -> str:
    """Root-cause category from the case's ground-truth incidents."""
    if not case.run.incidents:
        return INSUFFICIENT
    return case.run.incidents[0].kind
