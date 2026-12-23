# Causal inference

The counterfactual / treatment-effect estimation for Engine 6 lives in the M5
package [`ai/world_model`](../world_model) — `causal.py` (uplift estimators:
naive, S-/T-/DR-learner) and `intervention_sim.py` (the interventional
data-generating process with known, held-out effects). Kept there so Engines 5
and 6 share one virtualenv, import bootstrap and CLI. Results:
`docs/experiments/DECISION_EVALUATION.md`.
