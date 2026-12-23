# Decision intelligence

The policy-bounded decision layer for Engine 6 lives in the M5 package
[`ai/world_model`](../world_model) — `policy.py` (deterministic safety
allowlist, min-uplift gate, rate limit, simulated execution + outcome tracking)
and `decision_eval.py` (PEHE, decision accuracy, policy value/regret, ablation
#5). Kept there so Engines 5 and 6 share one virtualenv, import bootstrap and
CLI. Results: `docs/experiments/DECISION_EVALUATION.md`.
