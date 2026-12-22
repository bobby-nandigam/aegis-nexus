# AI Research Plan — AEGIS Nexus

This document states the research questions behind each AI engine, the candidate
approaches to compare, and how each will be proven. It is a plan, not a results
document — measured results live in `MODEL_EVALUATION.md`, `ABLATION_STUDY.md`
and `BENCHMARK_RESULTS.md` once experiments have run. No approach is assumed
superior until shown experimentally; a simpler model that wins, wins.

## Engine 1 — Payment behaviour representation learning

- **RQ:** Can we learn embeddings of payment event sequences that capture
  behavioural similarity *without* relying on manual failure labels, and that
  generalize to unseen incident patterns?
- **Baseline:** hand-crafted features (rates, latencies, retry/error
  distributions) + classical clustering/nearest-neighbour.
- **Learned candidates:** self-supervised sequence models — masked-event
  prediction, contrastive learning over event windows, a compact temporal
  transformer. Compared head-to-head against the baseline.
- **Proof:** representation quality on held-out incidents; does learned
  similarity recover known-but-unlabelled structure better than the baseline?
- **Ablation #1:** remove the learned representation ⇒ learned behavioural
  similarity must collapse to the baseline.

## Engine 2 — Temporal heterogeneous graph intelligence

- **RQ:** Can a temporal graph over payment entities *discover* relationships
  that were not explicitly inserted, distinguishing observed from inferred edges?
- **Candidates:** temporal graph embeddings; heterogeneous GNNs; temporal graph
  anomaly detection. A non-graph correlation baseline is kept honest, not crippled.
- **Proof:** recovery of planted-but-hidden dependencies; false-edge rate.
- **Ablation #2:** remove temporal graph learning ⇒ cross-merchant relationship
  discovery must degrade.

## Engine 3 — Cross-merchant intelligence (the differentiator)

- **RQ:** Can the system identify genuinely *shared* incidents across
  independent merchants while rejecting coincidental co-anomalies, under
  different volumes and missing/delayed data?
- **Proof:** precision/recall of shared-incident detection vs merchant-local ML;
  confidence calibration; explicit false-correlation evaluation.
- **Privacy:** operates on aggregated/pseudonymous signals only; federated or
  privacy-preserving learning is used **only if actually implemented** and
  labelled as such — never claimed otherwise.

## Engine 4 — Autonomous investigation

- **RQ:** Can a multi-round, typed, evidence-gathering agent produce
  root-cause hypotheses that reference real evidence, revise on contradiction,
  and say "insufficient evidence" when warranted — beating a single LLM call?
- **Proof:** hypothesis accuracy vs ground truth; evidence-grounding rate;
  calibration; behaviour on adversarial/misleading-evidence scenarios.
- **Ablation #3:** remove the hypothesis engine ⇒ no autonomous evidence-based
  investigation remains.

## Engine 5 — Learned predictive world model

- **RQ:** Can we learn to predict plausible near-future system states and
  propagation from current state + history + learned relationships?
- **Candidates:** sequential/state-space predictors; latent world models.
- **Proof:** forecast error vs persistence/ARIMA baselines; calibrated intervals.
- **Ablation #4:** remove the world model ⇒ learned future-state simulation gone.

## Engine 6 — Counterfactual decision intelligence

- **RQ:** Can we estimate the *incremental* effect of an intervention, not just
  correlate recovery with it?
- **Candidates:** treatment-effect/uplift estimation, contextual bandits,
  off-policy evaluation; safe-RL framing for selection.
- **Proof:** uplift against a controlled baseline accounting for selection bias,
  confounding, delayed outcomes and failed interventions. A payment succeeding
  after an action never, by itself, counts as proof the action caused it.
- **Ablation #5:** remove the adaptive decision model ⇒ no learning from outcomes.

## Engine 7 — Episodic memory & continuous learning

- **RQ:** Does retrieving prior incident experience measurably improve future
  investigations and decisions?
- **Proof:** improvement over repeated incidents with controls.
- **Safety:** unverified agent conclusions never become ground-truth training
  labels; human corrections and model rollback are supported.
- **Ablation #6:** remove episodic memory ⇒ no experience-based improvement.

## Cross-cutting

Reproducibility (seeds, splits, temporal holdouts, CIs), no data leakage between
near-identical synthetic incidents, and version tracking for every model.
