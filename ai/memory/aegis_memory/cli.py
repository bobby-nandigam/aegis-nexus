"""M6 experiment entry point (Engine 7 — episodic memory + continuous learning).

Examples:
    python -m aegis_memory.cli --quick
    python -m aegis_memory.cli --seeds 1 2 3 4 5 --write-docs
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import _bootstrap  # noqa: F401  (extends sys.path for aegis_graph et al.)
from aegis_graph.config import CaseMix, CorpusConfig

from .config import ExperimentConfig
from .experiment import run_experiment
from .report import memory_md

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DOCS = _REPO_ROOT / "docs" / "experiments"
_ARTIFACTS = Path(__file__).resolve().parents[1] / ".artifacts"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus M6 episodic-memory experiment")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--quick", action="store_true", help="tiny single-seed smoke run")
    p.add_argument("--write-docs", action="store_true")
    args = p.parse_args(argv)

    cfg = ExperimentConfig(seeds=tuple(args.seeds))
    if args.quick:
        cfg = ExperimentConfig(
            seeds=(1,),
            mix=CaseMix(systemic_per_effect=3, storm=5, isolated=4),
            corpus=CorpusConfig(merchants=30, events_per_run=9_000, window_minutes=180.0,
                                systemic_size=8, storm_size=6))

    results = run_experiment(cfg)

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m6_results.json").write_text(json.dumps(results, indent=2))
    print(f"\nResults JSON → {_ARTIFACTS / 'm6_results.json'}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        (_DOCS / "MEMORY_EVALUATION.md").write_text(memory_md(results))
        print(f"Docs → {_DOCS / 'MEMORY_EVALUATION.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
