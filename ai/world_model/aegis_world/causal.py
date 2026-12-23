"""Engine 6 — counterfactual decision intelligence.

Each system estimates the conditional effect of every action vs. no action and
recommends an action. They range from the naive observational contrast (the
thing that must *not* count as proof) to a doubly-robust learner that adjusts
for the confounded logging policy, plus two non-learning policies used for
ablation #5 (remove the adaptive decision model ⇒ no learning from outcomes).

All estimators see only (context x, logged action, observed outcome). None sees
the true effect or the logging propensity.
"""
from __future__ import annotations

import numpy as np
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.linear_model import LogisticRegression

from .config import ACTIONS

_NONE = ACTIONS.index("none")


def _train_matrix(episodes):
    obs = [e for e in episodes if e.y_obs is not None]   # drop censored (delayed) outcomes
    X = np.vstack([e.x for e in obs])
    a = np.array([e.a_obs for e in obs])
    y = np.array([e.y_obs for e in obs], dtype=float)
    return X, a, y


def _gbr():
    return GradientBoostingRegressor(n_estimators=120, max_depth=3,
                                     learning_rate=0.05, random_state=0)


class DecisionSystem:
    name = "base"
    uses_context = True       # conditions recommendation on x
    uses_outcomes = True      # learns from observed outcomes

    def fit(self, episodes):  # noqa: D401
        return self

    def cate(self, x: np.ndarray) -> np.ndarray:
        """Estimated expected effect of each ACTION vs none (none entry == 0)."""
        raise NotImplementedError


class NaiveCorrelate(DecisionSystem):
    """uplift(a) = mean(Y | logged action = a) − mean(Y | none). No adjustment,
    constant in x: the confounded 'it-recovered-after-we-acted' estimate."""
    name = "naive"

    def fit(self, episodes):
        _X, a, y = _train_matrix(episodes)
        base = y[a == _NONE].mean() if (a == _NONE).any() else y.mean()
        self._u = np.zeros(len(ACTIONS))
        for j in range(len(ACTIONS)):
            self._u[j] = (y[a == j].mean() - base) if (a == j).any() else 0.0
        self._u[_NONE] = 0.0
        return self

    def cate(self, x):
        return self._u.copy()


class SLearner(DecisionSystem):
    """One outcome model g(x, action); τ̂(x,a) = g(x,a) − g(x,none)."""
    name = "s_learner"

    def fit(self, episodes):
        X, a, y = _train_matrix(episodes)
        A = np.eye(len(ACTIONS))[a]
        self._g = _gbr().fit(np.hstack([X, A]), y)
        self._k = X.shape[1]
        return self

    def _pred(self, x, j):
        A = np.eye(len(ACTIONS))[j]
        return float(self._g.predict(np.hstack([x, A]).reshape(1, -1))[0])

    def cate(self, x):
        base = self._pred(x, _NONE)
        return np.array([self._pred(x, j) - base for j in range(len(ACTIONS))])


class TLearner(DecisionSystem):
    """A separate outcome model per action; τ̂(x,a) = g_a(x) − g_none(x)."""
    name = "t_learner"

    def fit(self, episodes):
        X, a, y = _train_matrix(episodes)
        self._g = {}
        self._fallback = {}
        for j in range(len(ACTIONS)):
            m = a == j
            if m.sum() >= 8:
                self._g[j] = _gbr().fit(X[m], y[m])
            else:                                   # too few samples: constant mean
                self._fallback[j] = float(y[m].mean()) if m.any() else float(y.mean())
        return self

    def _pred(self, x, j):
        if j in self._g:
            return float(self._g[j].predict(x.reshape(1, -1))[0])
        return self._fallback[j]

    def cate(self, x):
        base = self._pred(x, _NONE)
        return np.array([self._pred(x, j) - base for j in range(len(ACTIONS))])


class DRLearner(DecisionSystem):
    """Doubly-robust learner: a propensity model e(a|x) and an outcome model
    μ(x,a) form AIPW pseudo-outcomes for each action vs none; a final regressor
    fits τ̂_a(x) on them. Adjusts for the confounded logging policy."""
    name = "dr_learner"

    def __init__(self, clip: float = 0.03):
        self.clip = clip

    def fit(self, episodes):
        X, a, y = _train_matrix(episodes)
        n = len(y)
        # Propensity e(a|x): multinomial logistic over actions actually observed.
        present = sorted(set(a.tolist()))
        self._prop = LogisticRegression(max_iter=1000)
        if len(present) > 1:
            self._prop.fit(X, a)
        self._present = present
        E = self._propensity(X, a.shape[0])     # n x |ACTIONS|
        # Outcome model μ(x,a) via an S-learner.
        A = np.eye(len(ACTIONS))[a]
        mu = _gbr().fit(np.hstack([X, A]), y)
        self._mu = mu

        def mu_pred(j):
            Aj = np.tile(np.eye(len(ACTIONS))[j], (n, 1))
            return mu.predict(np.hstack([X, Aj]))

        mu_none = mu_pred(_NONE)
        ec = np.clip(E[:, _NONE], self.clip, 1.0)
        dr_none = mu_none + (a == _NONE) / ec * (y - mu_none)

        self._tau = {}
        self._fallback = {}
        for j in range(len(ACTIONS)):
            if j == _NONE:
                continue
            mu_j = mu_pred(j)
            ej = np.clip(E[:, j], self.clip, 1.0)
            dr_j = mu_j + (a == j) / ej * (y - mu_j)
            psi = dr_j - dr_none                 # AIPW pseudo-effect per sample
            if (a == j).sum() >= 8:
                self._tau[j] = _gbr().fit(X, psi)
            else:
                self._fallback[j] = float(psi.mean())
        self._k = X.shape[1]
        return self

    def _propensity(self, X, n):
        E = np.full((n, len(ACTIONS)), 1.0 / len(ACTIONS))
        if len(self._present) > 1:
            P = self._prop.predict_proba(X)
            for col, cls in enumerate(self._prop.classes_):
                E[:, cls] = P[:, col]
        return E

    def cate(self, x):
        out = np.zeros(len(ACTIONS))
        for j in range(len(ACTIONS)):
            if j == _NONE:
                continue
            if j in self._tau:
                out[j] = float(self._tau[j].predict(x.reshape(1, -1))[0])
            else:
                out[j] = self._fallback.get(j, 0.0)
        return out


class FixedPolicy(DecisionSystem):
    """Ablation #5: a fixed default action, no learning from outcomes."""
    name = "fixed"
    uses_context = False
    uses_outcomes = False

    def __init__(self, action: str = "reroute"):
        self.action = ACTIONS.index(action)

    def cate(self, x):
        u = np.zeros(len(ACTIONS))
        u[self.action] = 1.0    # always prefers the fixed action (policy layer may veto)
        return u


class RandomPolicy(DecisionSystem):
    """A non-learning random-action policy (reference point for ablation #5)."""
    name = "random"
    uses_context = False
    uses_outcomes = False

    def __init__(self, seed: int = 0):
        self._rng = np.random.default_rng(seed)

    def cate(self, x):
        u = np.zeros(len(ACTIONS))
        u[self._rng.integers(1, len(ACTIONS))] = 1.0
        return u


def build_systems(seed: int) -> dict[str, DecisionSystem]:
    return {
        "naive": NaiveCorrelate(),
        "s_learner": SLearner(),
        "t_learner": TLearner(),
        "dr_learner": DRLearner(),
        "fixed": FixedPolicy("reroute"),
        "random": RandomPolicy(seed),
    }


SYSTEMS = ("naive", "s_learner", "t_learner", "dr_learner", "fixed", "random")
FULL_SYSTEM = "dr_learner"
ABLATED_SYSTEM = "fixed"
