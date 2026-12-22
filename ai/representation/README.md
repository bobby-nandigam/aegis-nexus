# Engine 1 — Payment-behaviour representation learning (M2)

Learns embeddings of payment event sequences **without failure labels** and
measures whether they recover ground-truth incident structure better than a
classical hand-crafted baseline. See `AI_RESEARCH.md` (Engine 1) and
`EXPERIMENTAL_METHODOLOGY.md`. Results live in `docs/experiments/MODEL_EVALUATION.md`
and `docs/experiments/ABLATION_STUDY.md` — generated from runs, never hand-typed.

## What's here

- **Unit:** `(merchant, time-window)` segment derived from the M1 event stream.
- **Tokens** encode behaviour only — event type/status/error/method + bucketed
  latency and webhook-delay — and **never** entity ids (issuer/processor/
  dependency/merchant), so similarity reflects behaviour, not a shared-id lookup.
- **Systems compared:** hand-crafted-feature **baseline** (= the ablation-#1
  system) vs four learned readouts of the SSL models: masked-event (hidden,
  mean⊕max), contrastive (hidden), **masked-surprise** (the model's own
  reconstruction-error signature), and masked-combined (hidden ⊕ surprise).
- **Splits:** primary = held-out incident families (generalization to unseen
  incidents); secondary = temporal holdout.
- **Metrics:** clustering ARI/NMI/purity + retrieval P@k (label-macro and
  incident-only), mean ± 95% CI across seeds.
- **Ablation #1:** removing the learned encoder reduces the system to exactly the
  baseline — enforced by `tests/test_ablation_contract.py`.

## Setup

```bash
cd ai/representation
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
```

CPU-only, deterministic, single-threaded (ADR 0002). No GPU required.

## Reproduce

```bash
.venv/bin/python -m pytest -q                       # unit tests + ablation contract
.venv/bin/python -m aegis_repr.cli --quick          # fast smoke run (1 seed, tiny)
.venv/bin/python -m aegis_repr.cli --seeds 1 2 3 --write-docs   # full run + regenerate docs
```

Raw per-seed results are written to `.artifacts/` (git-ignored); the committed
record is the two generated docs under `docs/experiments/`.

## M2 finding (summary)

First run: plain mean-pooled SSL embeddings lost badly to the baseline (incident
P@k ≈ 0.20 vs 0.63) — the sparse incident signal was diluted by pooling while the
baseline's ratio features amplified it. Increasing training budget (probed to 20
epochs / d_model 96) did not help.

Engine-1 redesign (this is what's in the code): anomaly-aware mean⊕max pooling
and, crucially, a **reconstruction-error ("surprise") representation** derived
from the masked model's own likelihood. The surprise readout closed almost the
entire gap — incident P@k ≈ 0.56 vs the baseline's 0.63, Δ≈−0.07 with
overlapping CIs — and dwarfed the naive hidden-state readouts. Naive
concatenation of hidden ⊕ surprise *hurt* (high-dim hidden noise swamps the
11-dim surprise signal).

Honest conclusion: the learned density model demonstrably carries most of the
baseline's discriminative power through its surprise signature (a genuinely
AI-native signal), but on this synthetic data it does **not** exceed the
hand-crafted baseline, and still lags on clustering (ARI/NMI). Reported as-is,
no CI-positive gain — not tuned to manufacture a win.
