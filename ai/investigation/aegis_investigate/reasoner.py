"""Reasoners behind one interface (the production-swappable seam).

  * StructuredReasoner  — the full Engine-4 hypothesis engine: iterative evidence
      gathering, competing hypotheses, an explicit contradiction rule (broad but
      signatures disagree ⇒ coincidental, not one cause), confidence, and an
      "insufficient evidence" path. Offline, deterministic, no training.
  * SingleShotReasoner  — the "single pass" baseline: a nearest-centroid
      classifier over the full evidence vector, fit on train cases. Uses all the
      evidence at once, but no iteration, no contradiction reasoning, no
      abstention. Honestly implemented, not weakened.
  * AblatedReasoner     — ablation #3: the hypothesis engine removed. A fixed
      breadth-only rule; no competition, no agreement, no abstention.

An LLM reasoner implements the same `investigate(ctx) -> InvestigationReport` and
drops in here; whichever scores best is chosen in production.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol

import numpy as np
from sklearn.preprocessing import StandardScaler

from .config import HYPOTHESES, INSUFFICIENT, ReasonerConfig
from .evidence import ALL_TOOLS, IncidentContext, EvidenceItem

_EFFECT_BY_CODE = {0.0: "systemic_latency", 1.0: "systemic_failrate", 2.0: "systemic_webhook"}


@dataclass(slots=True)
class InvestigationReport:
    hypothesis: str
    confidence: float
    cited_evidence: list[EvidenceItem] = field(default_factory=list)
    reasoning: list[str] = field(default_factory=list)
    contradictions: list[str] = field(default_factory=list)
    abstained: bool = False


class Reasoner(Protocol):
    name: str
    def investigate(self, ctx: IncidentContext) -> InvestigationReport: ...


def _evidence_vector(ctx: IncidentContext) -> np.ndarray:
    return np.array([ALL_TOOLS[k](ctx).value for k in ("breadth", "community", "agreement",
                                                        "dominant_effect", "onset_sync")], dtype=float)


# --- full structured engine --------------------------------------------------

class StructuredReasoner:
    name = "structured"

    def __init__(self, cfg: ReasonerConfig):
        self.cfg = cfg

    def investigate(self, ctx: IncidentContext) -> InvestigationReport:
        c = self.cfg
        rep = InvestigationReport(hypothesis=INSUFFICIENT, confidence=0.0)

        # Round 1 — how broad, and is there a coherent community?
        breadth = ALL_TOOLS["breadth"](ctx); community = ALL_TOOLS["community"](ctx)
        agreement = ALL_TOOLS["agreement"](ctx)
        rep.cited_evidence += [breadth, community, agreement]
        b, cs, ag = breadth.value, community.value, agreement.value
        rep.reasoning.append(f"breadth={b:.2f}, community={cs:.0f}, agreement={ag:.2f}")

        few = b <= c.breadth_isolated
        broad = b >= c.breadth_systemic
        coherent = (ag >= c.coherence_shared) and (cs >= 1)

        if few:
            rep.hypothesis = "merchant_regression"
            rep.confidence = _conf(c.breadth_isolated - b, scale=c.breadth_isolated)
            rep.reasoning.append("few merchants anomalous ⇒ isolated merchant regression")
            return _finalize(rep, c)

        if broad and coherent:
            # Round 2 — which effect?
            dom = ALL_TOOLS["dominant_effect"](ctx)
            rep.cited_evidence.append(dom)
            rep.hypothesis = _EFFECT_BY_CODE.get(dom.value, "systemic_failrate")
            rep.confidence = _conf(min(ag - c.coherence_shared + 0.2, 0.6), scale=0.6)
            rep.reasoning.append(f"broad + coherent signatures ⇒ systemic; dominant effect sets kind")
            return _finalize(rep, c)

        if broad and not coherent:
            # Round 3 — contradiction: broad anomaly but signatures disagree.
            onset = ALL_TOOLS["onset_sync"](ctx)
            rep.cited_evidence.append(onset)
            rep.contradictions.append(
                f"breadth {b:.2f} suggests a systemic incident, but signature agreement "
                f"{ag:.2f} < {c.coherence_shared} contradicts one shared cause")
            rep.hypothesis = "coincidental"
            rep.confidence = _conf(c.coherence_shared - ag, scale=c.coherence_shared)
            rep.reasoning.append("broad but incoherent ⇒ coincidental co-anomalies, not a shared cause")
            return _finalize(rep, c)

        rep.reasoning.append("signal neither clearly isolated nor clearly broad")
        return _finalize(rep, c)  # stays insufficient_evidence


def _conf(margin: float, scale: float) -> float:
    return float(np.clip(0.4 + 0.55 * (margin / scale if scale else 0.0), 0.0, 0.98))


def _finalize(rep: InvestigationReport, c: ReasonerConfig) -> InvestigationReport:
    if rep.hypothesis == INSUFFICIENT or rep.confidence < c.min_confidence:
        if rep.hypothesis != INSUFFICIENT:
            rep.reasoning.append(f"confidence {rep.confidence:.2f} < {c.min_confidence} ⇒ insufficient evidence")
        rep.hypothesis = INSUFFICIENT
        rep.abstained = True
        rep.confidence = max(rep.confidence, 0.0)
    return rep


# --- single-pass baseline (trained nearest-centroid) -------------------------

class SingleShotReasoner:
    name = "single_shot"

    def __init__(self):
        self.scaler = StandardScaler()
        self.classes: list[str] = []
        self.centroids: np.ndarray | None = None

    def fit(self, contexts: list[IncidentContext], labels: list[str]) -> "SingleShotReasoner":
        X = np.vstack([_evidence_vector(c) for c in contexts])
        Xs = self.scaler.fit_transform(X)
        self.classes = sorted(set(labels))
        self.centroids = np.vstack([Xs[np.array(labels) == k].mean(axis=0) for k in self.classes])
        return self

    def investigate(self, ctx: IncidentContext) -> InvestigationReport:
        v = self.scaler.transform(_evidence_vector(ctx).reshape(1, -1))[0]
        d = np.linalg.norm(self.centroids - v, axis=1)
        probs = np.exp(-d); probs /= probs.sum()
        i = int(np.argmax(probs))
        cited = [ALL_TOOLS[k](ctx) for k in ("breadth", "community", "agreement", "dominant_effect", "onset_sync")]
        return InvestigationReport(hypothesis=self.classes[i], confidence=float(probs[i]),
                                   cited_evidence=cited,
                                   reasoning=["single-pass nearest-centroid over evidence vector"])


# --- ablation #3: no hypothesis engine ---------------------------------------

class AblatedReasoner:
    name = "ablated"

    def __init__(self, cfg: ReasonerConfig):
        self.cfg = cfg

    def investigate(self, ctx: IncidentContext) -> InvestigationReport:
        breadth = ALL_TOOLS["breadth"](ctx)
        b = breadth.value
        # Fixed breadth-only rule: broad ⇒ a systemic cause (no effect ID, no
        # agreement, no competition, no abstention); otherwise merchant regression.
        hyp = "systemic_failrate" if b >= self.cfg.breadth_systemic else "merchant_regression"
        return InvestigationReport(hypothesis=hyp, confidence=0.5, cited_evidence=[breadth],
                                   reasoning=["breadth-only rule (hypothesis engine removed)"])
