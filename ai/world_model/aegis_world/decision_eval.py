"""Engine 6 metrics: does the decision engine estimate the *incremental* effect
of an action (not merely correlate recovery with it), and does acting on its
estimates improve outcomes under a bounded policy?

Per system, over held-out episodes:
  * pehe              — √mean (τ̂(x,a) − τ_true(x,a))² over non-null actions
                        (uplift-estimation error; None for non-estimating policies).
  * sign_error_rate   — of real effects (|τ_true| > threshold), the fraction whose
                        estimated effect has the WRONG sign (confounding symptom).
  * decision_accuracy — fraction of episodes whose executed action equals the
                        oracle-best action (do-nothing when nothing truly helps).
  * policy_value      — mean simulated outcome under policy-bounded execution.
  * policy_regret     — mean (oracle-best outcome − achieved outcome).
Reference rows (not per-system): none_value (never act) and oracle_value.
Across seeds: mean ± t-based 95% CI.
"""
from __future__ import annotations

import numpy as np

from .config import ACTIONS
from .policy import PolicyEngine

_NONE = ACTIONS.index("none")
ESTIMATING = {"naive", "s_learner", "t_learner", "dr_learner"}
METRICS = ("pehe", "sign_error_rate", "decision_accuracy", "policy_value", "policy_regret")


def _oracle_action(true_cate: np.ndarray, thr: float) -> int:
    j = int(np.argmax(true_cate))
    return j if true_cate[j] > thr else _NONE


def evaluate_system(name, system, episodes, engine: PolicyEngine, sign_thr: float) -> dict:
    decisions = engine.execute_batch(system, episodes)

    # Estimation quality (only where the system estimates an effect).
    pehe = sign_err = None
    if name in ESTIMATING:
        sq, n_sq = 0.0, 0
        sign_wrong, sign_total = 0, 0
        for ep in episodes:
            est = system.cate(ep.x)
            for j in range(len(ACTIONS)):
                if j == _NONE:
                    continue
                sq += (est[j] - ep.true_cate[j]) ** 2
                n_sq += 1
                if abs(ep.true_cate[j]) > sign_thr:
                    sign_total += 1
                    if np.sign(est[j]) != np.sign(ep.true_cate[j]):
                        sign_wrong += 1
        pehe = float(np.sqrt(sq / n_sq)) if n_sq else None
        sign_err = (sign_wrong / sign_total) if sign_total else None

    correct = 0
    pv = regret = 0.0
    for ep, d in zip(episodes, decisions):
        oracle = _oracle_action(ep.true_cate, sign_thr)
        correct += int(d.executed == oracle)
        pv += d.realized
        regret += d.best_possible - d.realized
    n = len(episodes)
    return {
        "pehe": pehe,
        "sign_error_rate": sign_err,
        "decision_accuracy": correct / n if n else None,
        "policy_value": pv / n if n else None,
        "policy_regret": regret / n if n else None,
    }


def reference_values(episodes, sign_thr: float) -> dict:
    n = len(episodes)
    if not n:
        return {"none_value": None, "oracle_value": None}
    none_v = sum(ep.y_none for ep in episodes) / n
    oracle_v = sum(ep.y_none + max(0.0, float(ep.true_cate.max())) for ep in episodes) / n
    return {"none_value": none_v, "oracle_value": oracle_v}
