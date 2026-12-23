"""Deterministic policy layer: policy-bounded simulated execution + outcome
tracking.

This is the *deterministic* half of the decision loop (kept strictly separate
from the learned estimator, per the project's safety rule). A learned system
proposes an action; this layer decides what may actually run:

  1. **Safety allowlist** — only actions permitted for the incident kind.
  2. **Minimum-uplift gate** — do nothing unless the estimated benefit clears a
     threshold (an unsure model should not act).
  3. **Rate limit** (opt-in) — at most N aggressive actions per decision window,
     a realistic operational bound.

It then "executes" in simulation and tracks the outcome. Because the ground-truth
potential outcomes are known (`intervention_sim`), the realized outcome of the
executed action is `y_none + true_cate[executed]` — no action's success is ever
assumed from the fact that recovery followed it.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .config import ACTIONS, PolicyConfig

_NONE = ACTIONS.index("none")
_AGGRESSIVE = {ACTIONS.index(a) for a in ("reroute", "failover")}


@dataclass(slots=True)
class Decision:
    recommended: int        # action the learned system proposed
    executed: int           # action the policy layer allowed to run
    vetoed: bool            # recommendation changed by a policy constraint
    reason: str
    realized: float         # simulated outcome of the executed action
    counterfactual_none: float   # outcome had we done nothing
    best_possible: float    # outcome of the oracle-best action


class PolicyEngine:
    def __init__(self, cfg: PolicyConfig):
        self.cfg = cfg

    def _recommend(self, cate: np.ndarray, scenario: str) -> tuple[int, str]:
        """Argmax estimated effect, then apply the uplift gate and allowlist."""
        allowed = set(self.cfg.allow.get(scenario, ("none",)))
        order = np.argsort(cate)[::-1]
        for j in order:
            if ACTIONS[j] == "none":
                return _NONE, "no-action preferred"
            if cate[j] < self.cfg.min_uplift:
                return _NONE, "below min-uplift gate"
            if ACTIONS[j] in allowed:
                return int(j), "recommended"
            # else: not permitted for this kind — keep scanning lower-ranked actions
        return _NONE, "no permitted action"

    def execute_batch(self, system, episodes, enforce_rate_limit: bool = False,
                      group_size: int = 20) -> list[Decision]:
        decisions: list[Decision] = []
        aggressive_in_window = 0
        for i, ep in enumerate(episodes):
            if enforce_rate_limit and i % group_size == 0:
                aggressive_in_window = 0
            cate = system.cate(ep.x)
            rec, reason = self._recommend(cate, ep.scenario)
            executed, vetoed = rec, False
            if rec != _NONE and ACTIONS[rec] not in self.cfg.allow.get(ep.scenario, ("none",)):
                executed, vetoed, reason = _NONE, True, "not allowed for kind"
            if enforce_rate_limit and executed in _AGGRESSIVE:
                if aggressive_in_window >= self.cfg.max_aggressive_per_window:
                    executed, vetoed, reason = _NONE, True, "aggressive rate limit"
                else:
                    aggressive_in_window += 1
            if executed != rec and not vetoed:
                vetoed = executed != rec
            realized = ep.y_none + (ep.true_cate[executed] if executed != _NONE else 0.0)
            best = ep.y_none + max(0.0, float(ep.true_cate.max()))
            decisions.append(Decision(
                recommended=rec, executed=executed, vetoed=vetoed, reason=reason,
                realized=float(realized), counterfactual_none=ep.y_none, best_possible=best))
        return decisions


def tracking_summary(decisions: list[Decision]) -> dict:
    n = len(decisions)
    acted = sum(d.executed != _NONE for d in decisions)
    vetoed = sum(d.vetoed for d in decisions)
    uplift = sum(d.realized - d.counterfactual_none for d in decisions)
    return {"episodes": n, "acted": acted, "vetoed": vetoed,
            "mean_uplift_captured": uplift / n if n else 0.0}
