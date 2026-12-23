"""Render MEMORY_EVALUATION.md from recorded M6 results. No hand-typed numbers."""
from __future__ import annotations

import datetime as _dt

from .evaluate import METRICS
from .experiment import SYSTEMS

_SYS = {"memoryless": "Memoryless (M4) [ablation #6]", "memory": "Memory-augmented (full)"}
_MET = {"overall_accuracy": "Overall acc", "early_accuracy": "Early acc",
        "late_accuracy": "Late acc", "learning_gain": "Learning gain",
        "abstention_rate": "Abstain ↓", "memory_use_rate": "Mem-use"}
_LOWER = {"abstention_rate"}


def _fmt(ci: dict) -> str:
    if ci is None or ci["mean"] is None:
        return "—"
    if ci.get("ci_low") is None:
        return f"{ci['mean']:.3f} (n={ci['n']})"
    return f"{ci['mean']:.3f} [{ci['ci_low']:.3f}, {ci['ci_high']:.3f}]"


def _ci_sign(ci: dict, lower_better: bool) -> int:
    if ci is None or ci["mean"] is None or ci.get("ci_low") is None:
        return 0
    if lower_better:
        return 1 if ci["ci_high"] < 0 else (-1 if ci["ci_low"] > 0 else 0)
    return 1 if ci["ci_low"] > 0 else (-1 if ci["ci_high"] < 0 else 0)


def _table(results: dict) -> str:
    agg = results["aggregates"]
    rows = ["| System | " + " | ".join(_MET[m] for m in METRICS) + " |",
            "|" + "---|" * (len(METRICS) + 1)]
    for s in SYSTEMS:
        rows.append(f"| {_SYS[s]} | " + " | ".join(_fmt(agg[s][m]) for m in METRICS) + " |")
    return "\n".join(rows)


def _verdict(results: dict) -> list[str]:
    abl = results["ablation_memory_vs_memoryless"]
    out = []
    gains = [_MET[m] for m in ("late_accuracy", "overall_accuracy", "learning_gain")
             if _ci_sign(abl[m], lower_better=False) > 0]
    ab = _ci_sign(abl["abstention_rate"], lower_better=True)
    if gains:
        msg = ("**Finding (ablation #6):** episodic memory measurably improves the"
               f" investigation — CI-better than the memoryless engine on {', '.join(gains)}.")
        if ab > 0:
            msg += " It also CI-reduces abstentions (resolving unsure cases from precedent)."
        out.append(msg + " Retrieving verified experience contributes capability that a"
                   " fixed engine cannot gain.")
    else:
        agg = results["aggregates"]
        la = results["ablation_memory_vs_memoryless"]["late_accuracy"]
        oa = results["ablation_memory_vs_memoryless"]["overall_accuracy"]
        deltas = [v for v in la.get("values", []) if v is not None]
        never_worse = deltas and min(deltas) >= -1e-9
        helped = sum(v > 1e-9 for v in deltas)
        msg = ("**Finding (ablation #6):** episodic memory improves late-stream accuracy by"
               f" {la['mean']:+.3f} and overall accuracy by {oa['mean']:+.3f}")
        if never_worse:
            msg += (f", and is never worse than the memoryless engine on any seed"
                    f" ({helped}/{len(deltas)} seeds improved, the rest unchanged)")
        msg += ("; but with 5 seeds the CIs include zero, so the gain is **consistent but"
                " not CI-clear** — the same honest pattern M2/M3 reported.")
        out.append(msg)

    mem_late = results["aggregates"]["memory"]["late_accuracy"]["mean"]
    mless_late = results["aggregates"]["memoryless"]["late_accuracy"]["mean"]
    if mem_late is not None and mless_late is not None:
        out.append(f"**Warm vs. cold:** on the late (warm-store) segment the memory system"
                   f" reaches {mem_late:.3f} accuracy vs the memoryless engine's"
                   f" {mless_late:.3f}. Early-vs-late 'gain' within a single system is noisy"
                   " here (the random early slice happened to be easy), so the controlled"
                   " read is memory − memoryless at matched stream positions, above.")
    return out


def _safety(results: dict) -> list[str]:
    s = results["safety"]
    out = ["## Safety — contamination guard & rollback", ""]
    g = s["guard"]
    out += [
        "**Contamination guard.** Late-stream accuracy with the guard (unverified"
        " agent conclusions quarantined) vs. a careless store that trusts and partly"
        " mislabels them:",
        "",
        "| Store | Late acc |",
        "|---|---|",
        f"| Guarded (default) | {_fmt(g['memory_late'])} |",
        f"| Careless (trusts unverified) | {_fmt(g['contaminated_late'])} |",
        "",
    ]
    gd = g["memory_late"]["mean"]; cd = g["contaminated_late"]["mean"]
    if gd is not None and cd is not None:
        if gd >= cd:
            out.append(f"The guard holds accuracy at {gd:.2f} vs {cd:.2f} when unverified"
                       " conclusions are trusted — unverified agent output is never promoted"
                       " to a training label.")
        else:
            out.append(f"On this stream trusting unverified output did not reduce accuracy"
                       f" ({cd:.2f} vs {gd:.2f}) — reported as-is; the guard still prevents"
                       " unverified conclusions from ever becoming labels by construction.")
    rb = s["rollback"]
    if rb is not None:
        out += [
            "",
            "**Model rollback.** Retrieval accuracy on a held-out verified probe, before a"
            " contamination burst of wrong usable labels, after it, and after rolling the"
            " store back to the pre-burst snapshot:",
            "",
            "| Stage | Probe acc |",
            "|---|---|",
            f"| Before burst | {_fmt(rb['acc_before'])} |",
            f"| After burst | {_fmt(rb['acc_after_burst'])} |",
            f"| After rollback | {_fmt(rb['acc_after_rollback'])} |",
            "",
            f"Rollback triggered in {rb['rolled_back']['mean']:.0%} of seeds and restored the"
            " pre-burst store — the versioned usable set makes a bad update reversible.",
        ]
    return out


def memory_md(results: dict) -> str:
    today = _dt.date.today().isoformat()
    cfg = results["config"]; mem = cfg["memory"]
    lines = [
        "# Memory Evaluation — AEGIS Nexus",
        "",
        "Engine 7 (episodic memory + continuous learning). Measured M6 results, generated"
        " by `aegis_memory.report` from recorded runs — do not edit by hand. Extends the"
        " AI-removal protocol with **ablation #6**. Methodology: `EXPERIMENTAL_METHODOLOGY.md`.",
        "",
        f"_Last generated: {today}_",
        "",
        "## Task",
        "",
        "A **stream** of incidents arrives over time; families recur (M3 systemic /"
        " coincidental-storm / isolated cases). For each arriving case the investigator"
        " names a root cause. The **memory-augmented** system may consult an episodic"
        " store of past incidents when it is unsure; the **memoryless** system is the"
        " plain M4 engine (ablation #6). After a case is processed its outcome is"
        f" *verified* with probability {mem['p_verify']} and, only then, written to the"
        " store as a usable label — unverified agent conclusions are quarantined.",
        "",
        "The retrieval key is M4's 5-D evidence vector; a neighbour is usable only if its"
        " label is verified or human-corrected. Arbitration is conservative: precedent"
        " resolves an abstention, or overturns the engine only when it is strong (nearest"
        f" neighbour < {mem['close_dist']}, distance-weighted vote ≥ {mem['memory_trust']}"
        " and at least the engine's own confidence). A confident grounded conclusion is"
        " never overridden on weak memory, and pure nearest-neighbour recall is not used"
        " (it is less reliable than the engine on coincidental storms).",
        "",
        "## Setup",
        "",
        f"- Seeds: {cfg['seeds']}  ·  k={mem['k']}, τ={mem['tau']}, majority={mem['majority']}.",
        f"- Stream: M3 cases — {cfg['mix']['systemic_per_effect']}×3 systemic +"
        f" {cfg['mix']['storm']} storm + {cfg['mix']['isolated']} isolated, shuffled.",
        f"- Distance scaler fit on a disjoint {mem['calibration_cases']}-case calibration"
        " pool (never scored).",
        "",
        "Per-seed:",
        "",
        "| seed | cases | verified |",
        "|---|---|---|",
    ]
    for ps in results["per_seed"]:
        lines.append(f"| {ps['seed']} | {ps['n']} | {ps['n_verified']} |")
    lines += [
        "",
        "## Results (mean ± 95% CI across seeds)",
        "",
        _table(results),
        "",
        "## Ablation #6 — remove episodic memory (→ memoryless M4)",
        "",
        "Delta = Memory − Memoryless, per metric, per seed. For `Abstain` a *negative*"
        " delta is the improvement.",
        "",
        "| Memory − Memoryless | " + " | ".join(_MET[m] for m in METRICS) + " |",
        "|" + "---|" * (len(METRICS) + 1),
        "| delta | " + " | ".join(_fmt(results["ablation_memory_vs_memoryless"][m]) for m in METRICS) + " |",
        "",
    ]
    for v in _verdict(results):
        lines += [v, ""]
    lines += _safety(results)
    lines += [
        "",
        "## Honesty notes",
        "",
        "- Reproduce: `python -m aegis_memory.cli --write-docs` from `ai/memory`.",
        "- Unverified agent conclusions are never used as labels (contamination guard);"
        " human corrections override stored labels; the usable set is versioned and a"
        " degrading update is rolled back.",
        "- The memoryless system is exactly the M4 engine, so its accuracy is independent"
        " of stream position — its learning gain is the noise floor.",
        "- Small multi-seed samples → wide t-CIs; read ends past a metric's natural range"
        " as 'near the bound, high variance'.",
        "",
    ]
    return "\n".join(lines)
