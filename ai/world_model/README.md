# Engines 5 & 6 — World model + counterfactual decision intelligence (M5)

Two engines, one package (`aegis_world`), both driven by the frozen M1 simulator.
See `AI_RESEARCH.md` (Engines 5 & 6). Results (generated):
`docs/experiments/WORLD_MODEL_EVALUATION.md` and
`docs/experiments/DECISION_EVALUATION.md`.

## Engine 5 — learned predictive world model

Predicts the **next window's** four behavioural channels (`fail_rate`,
`lat_mean_k`, `wh_delay_mean_k`, webhook-drop) per merchant from the previous
windows, on a strict temporal holdout, through genuine regime shifts (clean +
incident runs).

- `forecast.py` — series construction + four systems: **persistence** (= the
  ablation-#4 system), **moving average**, **AR-lite** (ridge), and the **GRU
  world model** (Gaussian-NLL head → a mean *and* a per-input variance, i.e.
  calibrated prediction intervals).
- `world_eval.py` — RMSE, MAE, interval coverage, interval width; ablation #4.

## Engine 6 — counterfactual decision intelligence

Estimates the *incremental* effect of policy-bounded interventions under a
confounded logging policy, and chooses actions from it.

- `intervention_sim.py` — the data-generating process: **real** M2 covariates
  from M1-affected `(merchant, window)` episodes; **known, held-out** treatment
  effects; a **confounded** logging policy (severity → aggressive action);
  **failed interventions** and **delayed (censored) outcomes**. Ground-truth
  effects are used only for scoring (as M1 hides incident labels).
- `causal.py` — six systems: **naive correlate** (the "recovered-after-we-acted"
  contrast that must *not* count as proof), **S-/T-learner**, **DR-learner**
  (doubly-robust; the nominal full system), **fixed policy** (= the ablation-#5
  system, no learning from outcomes) and **random policy**.
- `policy.py` — the *deterministic* half of the loop (kept separate from the
  learned estimator): safety allowlist per incident kind, a minimum-uplift gate,
  an opt-in aggressive rate limit; policy-bounded **simulated execution** with
  outcome tracking against the do-nothing counterfactual.
- `decision_eval.py` — PEHE, sign-error, decision accuracy, policy value/regret;
  ablation #5.

## Setup & reproduce

```bash
cd ai/world_model
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt \
  --extra-index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pytest -q
.venv/bin/python -m aegis_world.cli --quick
.venv/bin/python -m aegis_world.cli --seeds 1 2 3 4 5 --write-docs
```

## M5 findings (summary)

**Engine 5 (ablation #4): the learned world model clears the bar.** The GRU is
CI-better than persistence on RMSE (−0.22) and MAE (−0.14) with much sharper
intervals at matched coverage. It does **not** beat the classical AR-lite
baseline on point error (CIs overlap) — consistent with M2/M3 (learned ≈
classical at this scale); its distinct contribution is a per-input calibrated
interval that is CI-*sharper* than AR-lite's, uncertainty neither baseline
produces natively.

**Engine 6 (ablation #5): learning from outcomes clearly earns its place.**
Acting on learned effects beats a non-learning fixed policy decisively
(decision-accuracy +0.39, policy value +0.04, regret −0.04; all CI-clear).
Covariate-adjusted uplift (S-/T-learner, PEHE ~0.04) CI-beats the naive
correlate (0.078) and decides better (~0.97 vs 0.82). Honestly, the
doubly-robust layer does **not** beat the simpler S-/T-learners here — the
capability comes from covariate adjustment, not the DR machinery — the same
"extra learned structure doesn't help" pattern M2/M3 found.
