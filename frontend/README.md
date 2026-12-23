# AEGIS Nexus — Console (M7)

An enterprise console (Vite + React/TS) that renders the **real exported outputs**
of the five intelligence engines — it does not fabricate data and needs no live
backend. It loads `public/data/validation_report.json`, written by the M7
validation harness.

Views: **Network Console** (overview + performance + merchant/tenant note),
**Investigation** (Engine 4 hypothesis, grounded evidence, reasoning trace),
**Network Graph** (Engines 2–3 cross-merchant discovery), **Prediction &
Decision** (Engine 5 forecast + Engine 6 counterfactual uplift, policy-bounded),
**Memory** (Engine 7 recall + safety), and **Benchmarks** (the systematic
ablation #1–#6 summary + measured performance).

## Run

```bash
# 1) Generate the real data (from the repo's validation package):
cd ../experiments/validation
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt \
  --extra-index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m aegis_validation.cli --all   # writes frontend/public/data/validation_report.json

# 2) Serve the console:
cd ../../frontend
npm install
npm run dev        # or: npm run build && npm run preview
```

`npm run build` type-checks (strict) and emits a static bundle to `dist/` that
can be hosted anywhere. The committed `public/data/validation_report.json` lets
the console render out of the box without regenerating.

Deferred per ADR 0002 until M7; see `docs/decisions/0002-technology-stack.md`.
