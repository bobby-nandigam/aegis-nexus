"""AEGIS Nexus — M5: world model (Engine 5) + counterfactual decision
intelligence (Engine 6).

Engine 5 learns to predict near-future per-merchant window state and emits
calibrated prediction intervals (`forecast.py`, `world_eval.py`). Engine 6
estimates the *incremental* effect of policy-bounded interventions under
selection bias and confounding, and chooses actions from it (`causal.py`,
`policy.py`, `decision_eval.py`).

Both engines are driven by the frozen M1 simulator: Engine 5 forecasts the real
behavioural channels; Engine 6's covariates are real M1 behavioural signatures
while the treatment effects, confounded assignment and outcomes come from an
explicit, documented data-generating process (`intervention_sim.py`) whose
ground-truth effects are held out of estimation and used only for scoring —
exactly as M1 hides incident labels.
"""
from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.5.0"
