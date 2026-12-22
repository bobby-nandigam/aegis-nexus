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
  system) vs a **masked-event** Transformer vs a **contrastive** encoder.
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

On this synthetic data, at this scale, the hand-crafted baseline **beats** both
self-supervised models on the held-out-family generalization eval, and the
ablation deltas are CI-negative. Increasing training budget (probed to 20 epochs
/ d_model 96) did not change the conclusion. This is reported as-is: the incident
signal is a sparse minority of events that mean-pooled SSL embeddings dilute,
while the baseline's ratio features amplify it. Per the methodology, this is a
finding that drives whether Engine 1 is redesigned before M3 — not something to
hide behind a tuned-to-win number.
