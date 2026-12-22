# Engines 2 & 3 — Temporal graph + cross-merchant discovery (M3)

Discovers genuinely *shared* incidents across merchants from a temporal
co-anomaly graph, and rejects coincidental co-anomalies — using pseudonymous
per-merchant behavioural signals only (never the routing ids that caused the
incident). See `AI_RESEARCH.md` (Engines 2 & 3). Results:
`docs/experiments/CROSS_MERCHANT_EVALUATION.md` (generated, no hand-typed numbers).

## Pipeline

1. **Anomaly** (`anomaly.py`) — per `(merchant, window)` behavioural-shift
   signature vs the merchant's own baseline (reuses M2 features; label-free).
2. **Graph** (`graph.py`) — temporal co-anomaly graph: edges join merchants
   anomalous in the *same* window with *similar* shift signatures.
3. **GNN** (`gnn.py`) — compact GCN trained unsupervised with Deep Graph Infomax
   (plain PyTorch, CPU — no PyTorch-Geometric, per ADR 0002).
4. **Detect** (`detect.py`) — four systems reduce to a merchant-affinity matrix;
   a shared incident = a connected component ≥ `min_community` above a
   train-calibrated threshold. Systems: `local` (count), `correlation`
   (non-graph), `graph_raw` (signature; the ablation-#2 system), `graph_gnn`
   (full). **Ablation #2** = `graph_gnn − graph_raw`.
5. **Evaluate** (`evaluate.py`) — shared-incident P/R/F1, group Jaccard, and the
   **false-correlation rate** on coincidental storms; mean ± 95% CI over seeds.

M3-local scenarios (`m3_scenarios.py`) keep the M1 simulator frozen while making
the task hard: **systemic** incidents hit a specific merchant subset with a
*coherent* signature; a **storm** hits a similar-sized subset at the same time
with *diverse* signatures and no shared cause (the false-correlation trap);
**isolated** hits one merchant. Breadth and timing cannot separate systemic from
storm — only signature coherence can.

## Setup & reproduce

```bash
cd ai/temporal_graph
uv venv --python 3.12 .venv
VIRTUAL_ENV=.venv uv pip install -r requirements.txt --extra-index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pytest -q
.venv/bin/python -m aegis_graph.cli --quick                     # smoke
.venv/bin/python -m aegis_graph.cli --seeds 1 2 3 4 5 --write-docs
```

## M3 finding (summary)

Two clear outcomes (5 seeds):

- **Cross-merchant graph structure works.** The signature co-anomaly graph
  rejects coincidental storms (false-correlation ≈ 0.30) where the count and
  time-correlation baselines cannot (≈ 0.90–1.0), with markedly higher F1
  (≈ 0.71 vs 0.44–0.60). The M3 deliverable — demonstrable cross-merchant
  discovery with false-correlation rejection — is met by the graph.
- **The learned GNN is not justified (ablation #2).** `graph_gnn` is CI-worse
  than the hand-built `graph_raw` on precision; the DGI-GNN reweighting does not
  improve discovery and tends to re-introduce false correlations. Same shape as
  M2: the structured method beats the learned component on this data. Reported
  as-is — this drives whether the GNN is redesigned before later milestones.
