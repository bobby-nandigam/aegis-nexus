# Development Roadmap — AEGIS Nexus

Milestone-driven. Work **stops after each milestone for review**. Each milestone
ends with a report: what was implemented, files changed, tests run and their
pass/fail results, experiments completed with measured numbers, and remaining
limitations. The repo stays runnable throughout; no milestone is "done" with
fabricated results.

## M0 — Foundations *(complete)*

Repo skeleton, canonical event schema, product spec, system architecture,
security + tenant-isolation model, experimental methodology, risk log, ADRs.
**No ML code.** Deliverable: a reviewable design foundation + a runnable empty
skeleton. **Review gate before any building.**

## M1 — Event infrastructure + simulator *(complete)*

Seeded synthetic payment network (100 merchants; **100k events first**,
generator parameterised to scale to 1M). Configurable incident scenarios with
hidden labels kept out of inference. Go ingestion with idempotency + tenant
boundaries; normalization to the canonical schema; Postgres store + replay.
JSON Schema in `schemas/events/`. Tests (unit + tenant-isolation + replay).
Writes DATASET_SPECIFICATION.md and API_SPECIFICATION.md.
**Deliverable:** working payment event infrastructure.

## M2 — First learned intelligence model

Classical baseline + one self-supervised representation model. Generalization
eval on held-out incident families; ablation #1. Writes MODEL_EVALUATION.md and
starts ABLATION_STUDY.md. **Deliverable:** a model that learns payment behaviour
from event sequences, with measured comparison to the baseline.

## M3 — Temporal graph intelligence

Temporal relationships; learned graph representations; shared-incident detection
vs merchant-local models; false-correlation evaluation; tenant/privacy
boundaries enforced on cross-merchant signals. **Deliverable:** demonstrable
cross-merchant incident discovery.

## M4 — Autonomous investigation

Typed investigation states, competing hypotheses, read-only evidence tools,
iterative revision, confidence calibration, contradiction detection,
"insufficient evidence" path, investigation reports. **Deliverable:** an AI
investigator for unfamiliar incidents, grounded in real evidence.

## M5 — World model + decision intelligence *(complete)*

Predictive future-state model; counterfactual/uplift intervention estimation;
policy-bounded **simulated** execution; outcome tracking. **Deliverable:** a
system that learns which interventions improve outcomes. Shipped as
`ai/world_model` (`aegis_world`): Engine 5 GRU world model with calibrated
intervals (ablation #4) and Engine 6 counterfactual decision intelligence over a
confounded interventional DGP with a deterministic policy/execution layer
(ablation #5). Evaluations: `WORLD_MODEL_EVALUATION.md`, `DECISION_EVALUATION.md`.
Both ablations are CI-clear positive; honest finding that neither the GRU over
AR-lite nor the DR-learner over the S-/T-learners is justified at this scale.

## M6 — Memory + continuous learning *(complete)*

Episodic incident store, retrieval, verified-outcome learning, human-correction
intake, contamination guards, model rollback. **Deliverable:** measurable
improvement over repeated incidents. Shipped as `ai/memory` (`aegis_memory`): a
retrieval-augmented investigator over a recurring-incident stream (ablation #6),
with a verified-only contamination guard, human corrections and versioned
rollback. Evaluation: `MEMORY_EVALUATION.md`. Honest finding: memory lifts
warm-store accuracy (~0.74 vs ~0.66) and is never worse on any seed, but the
5-seed gain is consistent-not-CI-clear; rollback cleanly recovers from an
injected contamination burst.

## M7 — Product interface + validation *(complete)*

Enterprise frontend (network console, investigation workspace, network graph,
prediction + decision interfaces, merchant portal, memory view); full benchmark
suite; systematic ablation studies; security + tenant-isolation + failure tests;
throughput/latency benchmarks. Writes BENCHMARK_RESULTS.md, DEPLOYMENT.md,
finalizes LIMITATIONS.md. **Deliverable:** a reproducible, demonstrable product
with an end-to-end scenario using actual model outputs. Shipped as
`experiments/validation` (`aegis_validation`: one superset venv runs all five
engines — e2e scenario, cross-engine ablation #1–#6 benchmark, measured
performance) and a React/TS console (`frontend/`) that renders the real exported
outputs. Results: `E2E_SCENARIO.md`, `BENCHMARK_RESULTS.md`, `DEPLOYMENT.md`.
Honest finding: 3 of 6 ablations are CI-clear wins (#3 investigation, #4 world
model, #5 decision); #1 is CI-worse than the baseline, and #2 and #6 are not
CI-clear — reported as measured.

**All milestones (M0–M7) are complete.**
