# Engine 7 — Episodic memory + continuous learning (M6)

A retrieval-augmented investigator that accumulates *verified* incident
experience over a stream and uses it to resolve cases the memoryless M4 engine
cannot. See `AI_RESEARCH.md` (Engine 7). Results (generated):
`docs/experiments/MEMORY_EVALUATION.md`.

## Pipeline

1. **Stream** (`stream.py`) — M3 cases (systemic / coincidental-storm / isolated)
   shuffled into an arrival order so incident families recur; each case carries a
   verification flag. A disjoint calibration pool fits the distance scaler.
2. **Features** (`features.py`) — the retrieval key is M4's 5-D evidence vector
   (breadth, community, agreement, dominant-effect, onset-sync) — the same
   pseudonymous signals the investigator reasons over.
3. **Episodic store** (`store.py`) — nearest-neighbour retrieval over the scaled
   key. Only **usable** episodes (verified outcomes or human corrections) are
   voted on; unverified agent conclusions are quarantined (the contamination
   guard). The usable set is **versioned** for rollback.
4. **Investigators** (`augmented.py`):
   - `MemorylessInvestigator` — the plain M4 engine (= **ablation #6**).
   - `MemoryAugmentedInvestigator` — consults precedent with conservative
     arbitration: it resolves abstentions and overturns the engine only when
     precedent is strong (close neighbour, high-agreement vote, ≥ the engine's
     confidence). Pure kNN recall is not used — measured to be less reliable than
     the engine on coincidental storms.
5. **Evaluate** (`evaluate.py`) — overall / early / late accuracy, learning gain,
   abstention and memory-use rates; mean ± 95% CI over 5 seeds.

## Setup & reproduce

```bash
cd ai/memory
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt   # no torch needed
.venv/bin/python -m pytest -q
.venv/bin/python -m aegis_memory.cli --quick
.venv/bin/python -m aegis_memory.cli --seeds 1 2 3 4 5 --write-docs
```

## M6 finding (summary)

Episodic memory improves late-stream (warm-store) accuracy to ~0.74 vs the
memoryless engine's ~0.66 (+0.082) and overall accuracy by +0.044, and is
**never worse** than the memoryless engine on any seed — but at 5 seeds the CIs
include zero, so the gain is **consistent but not CI-clear** (the same honest
pattern as M2/M3). Pure nearest-neighbour recall would sometimes beat and
sometimes badly underperform the engine (storms); the conservative arbitration
is what makes memory a reliable net positive.

Safety is built in and demonstrated: unverified agent conclusions never become
labels (contamination guard; a careless store that trusts them does not improve
accuracy here), human corrections override stored labels, and a contamination
burst that drops held-out retrieval accuracy ~0.78→0.68 is detected and **rolled
back** to the pre-burst snapshot (restored exactly), in the seeds where the drop
crosses the trigger.
