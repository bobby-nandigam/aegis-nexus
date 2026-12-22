# Experimental Methodology — AEGIS Nexus

Every capability claim must be traceable to a reproducible experiment. This
document fixes *how* we measure, so results cannot be cherry-picked after the
fact. Results themselves live in MODEL_EVALUATION.md, ABLATION_STUDY.md and
BENCHMARK_RESULTS.md (written once experiments have run).

## Reproducibility rules

- Fixed, recorded random seeds; the simulator is fully seed-reproducible.
- Train / validation / test splits with **temporal holdouts** (train on earlier
  windows, test on later) to reflect real deployment.
- **No data leakage:** near-identical synthetic incidents must not straddle
  train and test. Incident *families* are split, not just individual events.
- Multiple seeds per experiment; report mean ± confidence interval, not a single
  lucky run.
- Every model version is tracked; every reported number names the run that
  produced it.
- Baselines are implemented honestly and never artificially weakened.

## Systems compared

- **Baseline A:** static threshold-based monitoring.
- **Baseline B:** conventional anomaly detection.
- **Baseline C:** merchant-specific learned ML.
- **System D:** AEGIS with cross-merchant intelligence.
- **System E:** full AI-native investigation + predictive system.

## Metrics

Detection: incident precision, recall, false-positive rate, detection latency,
detection lead time. Discovery: cross-merchant discovery accuracy, false-
correlation rate, unseen-incident generalization. Reasoning: root-cause
hypothesis accuracy, evidence-retrieval quality, confidence calibration.
Prediction: forecast error, calibrated intervals. Decision: estimated treatment
effect, incremental recovery vs a controlled baseline. Systems: throughput,
end-to-end latency, model inference cost.

## The AI-removal (ablation) protocol — the most important experiment

For each core engine, run the full system vs the system with exactly that
component removed (and nothing else changed), on identical data and seeds:

1. No learned event representation.
2. No temporal graph intelligence.
3. No autonomous hypothesis engine.
4. No predictive world model.
5. No adaptive decision model.
6. No episodic memory.

Each ablation reports the capability delta (discovery, investigation quality,
generalization, prediction, decision quality, learning over repeated incidents).
A core AI component must cause a meaningful, measured capability loss when
removed. If a rule-based variant matches it, that is a finding: investigate and
redesign the component rather than hide the result.

## Honesty constraints

No fabricated metrics. No accuracy figure is reported unless an experiment
produced it. "Insufficient evidence" and negative results are reported, not
suppressed. Simulated, predicted, and experimentally-validated results are
always labelled distinctly.
