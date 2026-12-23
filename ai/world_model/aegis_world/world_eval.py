"""Engine 5 metrics: forecast accuracy and interval calibration.

Per system, on the temporal-holdout test windows (standardized channel space):
  * rmse       — root-mean-square forecast error over all points & channels.
  * mae        — mean absolute forecast error.
  * coverage   — fraction of true values inside the nominal prediction interval.
                 seq_gru uses its own predicted per-input variance; the other
                 systems use an empirical per-channel residual interval fit on
                 the TRAIN region (so coverage is defined and fair for all).
  * sharpness  — mean prediction-interval width (smaller is better, given that
                 coverage is close to nominal).
Across seeds: mean ± t-based 95% CI. Ablation #4 removes the learned world model
(→ persistence), reported as the error reduction it provides.
"""
from __future__ import annotations

import numpy as np
from scipy import stats as _st

METRICS = ("rmse", "mae", "coverage", "sharpness")


def _empirical_sigma(system, ds) -> np.ndarray:
    """Per-channel residual std of the system on the TRAIN region."""
    if len(ds.xtr) == 0:
        return np.ones(4)
    resid = ds.ytr - system.predict(ds.xtr)
    return resid.std(axis=0) + 1e-9


def evaluate_system(system, ds, pi_coverage: float) -> dict:
    if len(ds.xte) == 0:
        return {m: None for m in METRICS}
    pred = system.predict(ds.xte)
    err = pred - ds.yte
    rmse = float(np.sqrt((err ** 2).mean()))
    mae = float(np.abs(err).mean())

    z = float(_st.norm.ppf(0.5 + pi_coverage / 2))
    sig = system.sigma(ds.xte)
    if sig is None:
        sig = np.broadcast_to(_empirical_sigma(system, ds), pred.shape)
    half = z * sig
    inside = np.abs(err) <= half
    coverage = float(inside.mean())
    sharpness = float((2 * half).mean())
    return {"rmse": rmse, "mae": mae, "coverage": coverage, "sharpness": sharpness}
