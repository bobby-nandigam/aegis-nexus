"""Engine 5 — learned predictive world model.

Builds per-merchant time series of the four behavioural channels from the frozen
M1 simulator (clean runs plus incident runs, so the series contain regime shifts
the forecaster must track through). The task: predict the next window's channels
from the previous `context` windows (a strict temporal holdout).

Systems:
  * persistence     — ŷ = last observed window (also the ablation-#4 system).
  * moving_average  — ŷ = mean of the context windows.
  * ar_lite         — per-channel ridge autoregression on the flattened context.
  * seq_gru         — a compact GRU that predicts a mean AND a variance per
                      channel (Gaussian NLL), giving calibrated prediction
                      intervals — the learned world model.

Everything runs in standardized channel space (scaler fit on the TRAIN region),
so errors are comparable across channels and intervals are well defined.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from sklearn.linear_model import Ridge

from .config import CHANNEL_IDX, CHANNELS, ForecastConfig
from .simrun import build_run, repr_corpus
from aegis_repr.features import feature_matrix
from aegis_repr.segment import segment_run


@dataclass(slots=True)
class Series:
    key: str
    win_idx: list[int]       # ordered window indices
    chan: np.ndarray         # [T, 4] channel values (raw)


def build_series(seed: int, cfg: ForecastConfig) -> list[Series]:
    corpus = repr_corpus(merchants=cfg.merchants, events=cfg.events_per_run,
                         duration_hours=cfg.duration_hours,
                         window_minutes=cfg.window_minutes,
                         min_events_per_segment=cfg.min_events_per_segment)
    series: list[Series] = []
    for r in range(cfg.runs_per_seed):
        scenario = cfg.incident_scenarios[r % len(cfg.incident_scenarios)] if r % 2 == 1 else None
        run = build_run(run_id=f"fc-s{seed}-{r}", seed=seed * 100_019 + r * 29,
                        merchants=cfg.merchants, events=cfg.events_per_run,
                        duration_hours=cfg.duration_hours, scenario=scenario)
        segs = segment_run(run, corpus)
        if not segs:
            continue
        feats = feature_matrix(segs)
        chan = feats[:, list(CHANNEL_IDX)].copy()
        chan[:, 3] = -chan[:, 3]          # webhook-present → "drop" direction
        by_m: dict[str, list[tuple[int, np.ndarray]]] = {}
        for i, s in enumerate(segs):
            by_m.setdefault(s.merchant, []).append((s.window_idx, chan[i]))
        for m, rows in by_m.items():
            rows.sort(key=lambda x: x[0])
            series.append(Series(key=f"{run.run_id}:{m}",
                                  win_idx=[w for w, _ in rows],
                                  chan=np.vstack([c for _, c in rows])))
    return series


def _pairs(series: list[Series], context: int, idx_range) -> tuple[np.ndarray, np.ndarray]:
    """Context→next-window pairs whose target window index lies in idx_range and
    whose context+target span has contiguous window indices."""
    X, Y = [], []
    for s in series:
        T = len(s.win_idx)
        for t in range(context, T):
            span = s.win_idx[t - context:t + 1]
            if span[-1] - span[0] != context:         # require contiguity
                continue
            lo, hi = idx_range
            if not (lo <= s.win_idx[t] < hi):
                continue
            X.append(s.chan[t - context:t])
            Y.append(s.chan[t])
    if not X:
        return np.empty((0, context, 4)), np.empty((0, 4))
    return np.stack(X), np.stack(Y)


@dataclass(slots=True)
class Dataset:
    xtr: np.ndarray; ytr: np.ndarray
    xte: np.ndarray; yte: np.ndarray
    mean: np.ndarray; std: np.ndarray


def make_dataset(seed: int, cfg: ForecastConfig) -> Dataset:
    series = build_series(seed, cfg)
    # Temporal split by window index: first train_frac of the index range trains.
    max_w = max((max(s.win_idx) for s in series), default=0)
    cut = int(cfg.train_frac * (max_w + 1))
    # Scaler on the TRAIN region only.
    train_vals = np.vstack([s.chan[[i for i, w in enumerate(s.win_idx) if w < cut]]
                            for s in series if any(w < cut for w in s.win_idx)])
    mean = train_vals.mean(axis=0)
    std = train_vals.std(axis=0) + 1e-9
    for s in series:
        s.chan[:] = (s.chan - mean) / std
    xtr, ytr = _pairs(series, cfg.context, (0, cut))
    xte, yte = _pairs(series, cfg.context, (cut, max_w + 1))
    return Dataset(xtr, ytr, xte, yte, mean, std)


# --- Systems ----------------------------------------------------------------

class Forecaster:
    name = "base"
    emits_interval = False

    def fit(self, ds: Dataset):
        return self

    def predict(self, x: np.ndarray) -> np.ndarray:        # [N, context, 4] → [N, 4]
        raise NotImplementedError

    def sigma(self, x: np.ndarray) -> np.ndarray | None:   # predicted std per channel
        return None


class Persistence(Forecaster):
    name = "persistence"

    def predict(self, x):
        return x[:, -1, :].copy()


class MovingAverage(Forecaster):
    name = "moving_average"

    def predict(self, x):
        return x.mean(axis=1)


class ARLite(Forecaster):
    name = "ar_lite"

    def fit(self, ds):
        n = len(ds.xtr)
        self._m = Ridge(alpha=1.0).fit(ds.xtr.reshape(n, -1), ds.ytr) if n else None
        return self

    def predict(self, x):
        if self._m is None:
            return x[:, -1, :].copy()
        return self._m.predict(x.reshape(len(x), -1))


class SeqGRU(Forecaster):
    name = "seq_gru"
    emits_interval = True

    def __init__(self, cfg: ForecastConfig):
        self.cfg = cfg

    def fit(self, ds):
        import torch
        from torch import nn

        torch.manual_seed(0)
        c = self.cfg

        class Net(nn.Module):
            def __init__(self, hidden):
                super().__init__()
                self.gru = nn.GRU(4, hidden, batch_first=True)
                self.head = nn.Linear(hidden, 8)   # 4 means + 4 log-variances

            def forward(self, x):
                _, h = self.gru(x)
                out = self.head(h[-1])
                return out[:, :4], out[:, 4:]

        self._torch = torch
        self._net = Net(c.hidden)
        if len(ds.xtr) == 0:
            self._net = None
            return self
        xt = torch.tensor(ds.xtr, dtype=torch.float32)
        yt = torch.tensor(ds.ytr, dtype=torch.float32)
        opt = torch.optim.Adam(self._net.parameters(), lr=c.lr, weight_decay=c.weight_decay)
        for _ in range(c.epochs):
            opt.zero_grad()
            mu, logvar = self._net(xt)
            logvar = logvar.clamp(-6.0, 4.0)
            nll = 0.5 * (logvar + (yt - mu) ** 2 / torch.exp(logvar))
            nll.mean().backward()
            opt.step()
        self._net.eval()
        return self

    def _forward(self, x):
        t = self._torch.tensor(x, dtype=self._torch.float32)
        with self._torch.no_grad():
            mu, logvar = self._net(t)
            return mu.numpy(), logvar.clamp(-6.0, 4.0).numpy()

    def predict(self, x):
        if self._net is None:
            return x[:, -1, :].copy()
        return self._forward(x)[0]

    def sigma(self, x):
        if self._net is None:
            return None
        _mu, logvar = self._forward(x)
        return np.exp(0.5 * logvar)


def build_forecasters(cfg: ForecastConfig) -> dict[str, Forecaster]:
    return {"persistence": Persistence(), "moving_average": MovingAverage(),
            "ar_lite": ARLite(), "seq_gru": SeqGRU(cfg)}


SYSTEMS = ("persistence", "moving_average", "ar_lite", "seq_gru")
FULL_SYSTEM = "seq_gru"
ABLATED_SYSTEM = "persistence"       # ablation #4: no learned future-state model
