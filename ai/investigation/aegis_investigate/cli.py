"""M4 experiment entry point.

Examples:
    python -m aegis_investigate.cli --quick
    python -m aegis_investigate.cli --seeds 1 2 3 4 5 --write-docs
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from aegis_graph.config import CaseMix, CorpusConfig

from .config import ExperimentConfig
from .experiment import run_experiment
from .report import investigation_md

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DOCS = _REPO_ROOT / "docs" / "experiments"
_ARTIFACTS = Path(__file__).resolve().parents[1] / ".artifacts"


def _json_default(o):
    if dataclasses.is_dataclass(o):
        return dataclasses.asdict(o)
    if isinstance(o, frozenset):
        return sorted(o)
    raise TypeError(type(o))


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus M4 investigation experiment")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3, 4, 5])
    p.add_argument("--quick", action="store_true")
    p.add_argument("--write-docs", action="store_true")
    args = p.parse_args(argv)

    mix = CaseMix(systemic_per_effect=3, storm=4, isolated=4)
    corpus = CorpusConfig()
    if args.quick:
        args.seeds = [1]
        mix = CaseMix(systemic_per_effect=1, storm=2, isolated=2)
        corpus = CorpusConfig(merchants=30, events_per_run=8_000, systemic_size=8, storm_size=6)

    cfg = ExperimentConfig(seeds=tuple(args.seeds), mix=mix, corpus=corpus)
    results = run_experiment(cfg)

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m4_results.json").write_text(json.dumps(results, indent=2, default=_json_default))
    print(f"\nResults JSON → {_ARTIFACTS / 'm4_results.json'}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        (_DOCS / "INVESTIGATION_EVALUATION.md").write_text(investigation_md(results))
        print(f"Docs → {_DOCS / 'INVESTIGATION_EVALUATION.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
