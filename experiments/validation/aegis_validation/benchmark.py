"""Cross-engine benchmark + systematic ablation summary.

Runs each engine's own experiment (the same code that generated its evaluation
doc) and collects the real ablation #1–#6 result for a headline metric into one
table, with the honest verdict (CI-clear win / not CI-clear / CI-worse). Nothing
is hand-entered; every row is produced by re-running the engine here.
"""
from __future__ import annotations

from . import _bootstrap  # noqa: F401

# Each engine's experiment + config.
from aegis_repr.config import ExperimentConfig as M2Cfg
from aegis_repr.experiment import run_experiment as run_m2
from aegis_graph.config import ExperimentConfig as M3Cfg
from aegis_graph.experiment import run_experiment as run_m3
from aegis_investigate.config import ExperimentConfig as M4Cfg
from aegis_investigate.experiment import run_experiment as run_m4
from aegis_world.config import ExperimentConfig as M5Cfg
from aegis_world.experiment import run_experiment as run_m5
from aegis_memory.config import ExperimentConfig as M6Cfg
from aegis_memory.experiment import run_experiment as run_m6


def _verdict(ci: dict, lower_better: bool) -> str:
    if ci is None or ci["mean"] is None or ci.get("ci_low") is None:
        return "n/a"
    lo, hi = ci["ci_low"], ci["ci_high"]
    if lower_better:
        if hi < 0:
            return "CI-clear win"
        if lo > 0:
            return "CI-worse"
    else:
        if lo > 0:
            return "CI-clear win"
        if hi < 0:
            return "CI-worse"
    return "not CI-clear"


def _row(engine, ablation, system, metric, ci, lower_better):
    return {"engine": engine, "ablation": ablation, "comparison": system,
            "metric": metric, "lower_better": lower_better,
            "delta": ci, "verdict": _verdict(ci, lower_better)}


def run_benchmark(quick: bool = False, log=print) -> dict:
    seeds = (1, 2) if quick else None

    def cfg(C):
        return C(seeds=seeds) if seeds else C()

    rows = []

    log("[benchmark] M2 representation (ablation #1)…")
    r2 = run_m2(cfg(M2Cfg), log=lambda *a, **k: None)
    rows.append(_row("M2 representation", "#1 no learned representation",
                     "masked_surprise − baseline", "incident_precision_at_k",
                     r2["ablation_vs_baseline"]["masked_surprise"]["incident_precision_at_k"], False))

    log("[benchmark] M3 temporal graph (ablation #2)…")
    r3 = run_m3(cfg(M3Cfg), log=lambda *a, **k: None)
    rows.append(_row("M3 temporal graph", "#2 no learned graph (GNN→raw)",
                     "graph_gnn − graph_raw", "precision",
                     r3["ablation_gnn_vs_raw"]["precision"], False))

    log("[benchmark] M4 investigation (ablation #3)…")
    r4 = run_m4(cfg(M4Cfg), log=lambda *a, **k: None)
    rows.append(_row("M4 investigation", "#3 no hypothesis engine",
                     "structured − breadth-only", "accuracy",
                     r4["ablation_structured_vs_ablated"]["accuracy"], False))

    log("[benchmark] M5 world model + decision (ablations #4, #5)…")
    r5 = run_m5(cfg(M5Cfg), log=lambda *a, **k: None)
    rows.append(_row("M5 world model", "#4 no world model",
                     "gru − persistence", "rmse",
                     r5["engine5_world_model"]["ablation_seqgru_vs_persistence"]["rmse"], True))
    rows.append(_row("M5 decision", "#5 no adaptive decision model",
                     "dr_learner − fixed", "decision_accuracy",
                     r5["engine6_decision"]["ablation_dr_vs_fixed"]["decision_accuracy"], False))

    log("[benchmark] M6 memory (ablation #6)…")
    r6 = run_m6(cfg(M6Cfg), log=lambda *a, **k: None)
    rows.append(_row("M6 memory", "#6 no episodic memory",
                     "memory − memoryless", "late_accuracy",
                     r6["ablation_memory_vs_memoryless"]["late_accuracy"], False))

    wins = sum(r["verdict"] == "CI-clear win" for r in rows)
    return {"quick": quick, "rows": rows,
            "summary": {"ablations": len(rows), "ci_clear_wins": wins}}
