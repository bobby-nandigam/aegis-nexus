"""M5 experiment entry point (Engine 5 world model + Engine 6 decision).

Examples:
    python -m aegis_world.cli --quick
    python -m aegis_world.cli --seeds 1 2 3 4 5 --write-docs
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .config import ExperimentConfig, ForecastConfig, InterventionConfig
from .experiment import run_experiment
from .report import decision_md, world_model_md

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DOCS = _REPO_ROOT / "docs" / "experiments"
_ARTIFACTS = Path(__file__).resolve().parents[1] / ".artifacts"


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus M5 world-model + decision experiment")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--quick", action="store_true", help="tiny single-seed smoke run")
    p.add_argument("--write-docs", action="store_true")
    args = p.parse_args(argv)

    cfg = ExperimentConfig(seeds=tuple(args.seeds))
    if args.quick:
        cfg = ExperimentConfig(
            seeds=(1,),
            forecast=ForecastConfig(merchants=20, events_per_run=15_000,
                                    runs_per_seed=2, epochs=8),
            intervention=InterventionConfig(merchants=30, events_per_run=12_000,
                                            episodes_per_seed=4),
        )

    results = run_experiment(cfg)

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m5_results.json").write_text(json.dumps(results, indent=2))
    print(f"\nResults JSON → {_ARTIFACTS / 'm5_results.json'}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        (_DOCS / "WORLD_MODEL_EVALUATION.md").write_text(world_model_md(results))
        (_DOCS / "DECISION_EVALUATION.md").write_text(decision_md(results))
        print(f"Docs → {_DOCS / 'WORLD_MODEL_EVALUATION.md'}")
        print(f"Docs → {_DOCS / 'DECISION_EVALUATION.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
