# Engine 4 — Autonomous investigation (M4)

A typed, iterative, evidence-gathering investigator. Given an incident (M2
anomaly + M3 graph context), it forms competing root-cause hypotheses, gathers
read-only evidence, revises on contradiction, calibrates confidence, and answers
**"insufficient evidence"** rather than guess — grounded in real evidence (every
conclusion cites the evidence that produced it). See `AI_RESEARCH.md` (Engine 4).
Results: `docs/experiments/INVESTIGATION_EVALUATION.md` (generated).

## Pipeline

1. **Signature** (`signature.py`) — a focused 4-D behavioural shift per
   `(merchant, window)` (fail-rate, latency, webhook-delay, webhook-drop) vs the
   merchant's own baseline. M3's full-feature detector is too noisy at this
   granularity; these four stable aggregates select genuinely affected merchants.
2. **Evidence tools** (`evidence.py`) — read-only: breadth, coherent-community
   size, signature agreement, dominant effect, onset synchrony. Pseudonymous
   signals only; never routing ids.
3. **Reasoners** (`reasoner.py`), behind one swappable interface:
   - `StructuredReasoner` — the full hypothesis engine (iterative, competing
     hypotheses, an explicit contradiction rule, confidence, abstention).
   - `SingleShotReasoner` — the "single pass" baseline: a nearest-centroid
     classifier over the full evidence vector, trained per seed.
   - `AblatedReasoner` — ablation #3: the hypothesis engine removed (breadth-only).
   An LLM reasoner implements the same `investigate(ctx)` and drops in here;
   whichever performs best is chosen in production.
4. **Evaluate** (`evaluate.py`) — accuracy, storm false-conclusion rate, evidence
   grounding, abstention, calibration (ECE); mean ± 95% CI over 5 seeds.

## Setup & reproduce

```bash
cd ai/investigation
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt   # no torch needed
.venv/bin/python -m pytest -q
.venv/bin/python -m aegis_investigate.cli --quick
.venv/bin/python -m aegis_investigate.cli --seeds 1 2 3 4 5 --write-docs
```

## M4 finding (summary)

The first milestone where the AI-native component clearly earns its place.
Ablation #3 is **CI-clear positive**: removing the hypothesis engine measurably
hurts (accuracy +0.35, false-conclusion −0.50). The structured engine also beats
the trained single-pass baseline on accuracy (0.63 vs 0.50), false-conclusion
(0.00 vs 0.20) and calibration (ECE 0.19 vs 0.27), is 100% evidence-grounded, and
never blames a shared cause on a coincidental storm. The iterative,
contradiction-aware, abstaining investigation contributes real capability over
both a single pass and the ablation.

Thresholds are fixed expert-system constants chosen from the scenario design on
development seeds (not re-fit per seed); the single-pass baseline is trained per
seed. CIs are wide at 5 seeds with small per-seed test sets; the ablation-#3
finding is CI-clear regardless.
