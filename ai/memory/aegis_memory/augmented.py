"""The investigators.

* `MemorylessInvestigator` — the full M4 structured engine, no episodic memory.
  This is the **ablation #6** system: its behaviour is fixed, so its accuracy
  cannot improve as experience accumulates.
* `MemoryAugmentedInvestigator` — the same engine plus episodic precedent, with a
  conservative arbitration rule:
    - if the engine **abstains**, adopt the retrieved precedent (if any);
    - else adopt precedent only when it is **strong** — a close nearest
      neighbour, a high-agreement vote, and a vote confidence at least the
      engine's own. Otherwise keep the engine's grounded conclusion.
  So precedent resolves unsure cases and overturns a shaky call that strong
  experience contradicts, but never overrides a confident engine on weak memory.
  Pure nearest-neighbour recall is deliberately *not* used — it is less reliable
  than the engine on coincidental storms (measured), so memory assists rather
  than replaces.
"""
from __future__ import annotations

from dataclasses import dataclass

from . import _bootstrap  # noqa: F401
from aegis_investigate.config import INSUFFICIENT
from aegis_investigate.reasoner import StructuredReasoner


@dataclass(slots=True)
class Prediction:
    kind: str
    confidence: float
    abstained: bool
    used_memory: bool


def _weighted_vote(neighbours) -> tuple[str, float, float]:
    """Distance-weighted vote over [(kind, dist), ...]. Returns (kind, confidence,
    nearest_distance)."""
    weight: dict[str, float] = {}
    for kind, dist in neighbours:
        weight[kind] = weight.get(kind, 0.0) + 1.0 / (dist + 0.1)
    kind = max(weight, key=weight.get)
    total = sum(weight.values())
    nearest = min(d for _k, d in neighbours)
    return kind, weight[kind] / total, nearest


class MemorylessInvestigator:
    name = "memoryless"
    uses_memory = False

    def __init__(self, icfg):
        self._reasoner = StructuredReasoner(icfg.reasoner)

    def predict(self, ctx, feat=None, store=None) -> Prediction:
        rep = self._reasoner.investigate(ctx)
        return Prediction(rep.hypothesis, rep.confidence, rep.abstained, used_memory=False)


class MemoryAugmentedInvestigator:
    name = "memory"
    uses_memory = True

    def __init__(self, icfg, mcfg):
        self._reasoner = StructuredReasoner(icfg.reasoner)
        self.m = mcfg

    def predict(self, ctx, feat, store) -> Prediction:
        rep = self._reasoner.investigate(ctx)
        base = Prediction(rep.hypothesis, rep.confidence, rep.abstained, used_memory=False)

        neighbours = store.retrieve(feat, self.m.k, self.m.tau)
        if not neighbours:
            return base
        kind_m, conf_m, nearest = _weighted_vote(neighbours)

        if rep.abstained:
            return Prediction(kind_m, conf_m, abstained=(kind_m == INSUFFICIENT), used_memory=True)

        strong = (conf_m >= self.m.memory_trust and conf_m >= rep.confidence
                  and nearest < self.m.close_dist)
        if strong and kind_m != rep.hypothesis:
            return Prediction(kind_m, conf_m, abstained=False, used_memory=True)
        return base
