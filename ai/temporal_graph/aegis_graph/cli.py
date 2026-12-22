"""M3 experiment entry point.

Examples:
    python -m aegis_graph.cli --quick                 # fast smoke run
    python -m aegis_graph.cli --seeds 1 2 3 --write-docs
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from .config import CaseMix, CorpusConfig, ExperimentConfig, GNNConfig
from .experiment import run_experiment
from .report import cross_merchant_md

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
    p = argparse.ArgumentParser(description="AEGIS Nexus M3 cross-merchant experiment")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--merchants", type=int, default=60)
    p.add_argument("--events", type=int, default=20_000)
    p.add_argument("--epochs", type=int, default=40)
    p.add_argument("--quick", action="store_true", help="tiny fast smoke run")
    p.add_argument("--write-docs", action="store_true")
    args = p.parse_args(argv)

    mix = CaseMix()
    corpus = CorpusConfig(merchants=args.merchants, events_per_run=args.events)
    gnn = GNNConfig(epochs=args.epochs)
    if args.quick:
        args.seeds = [1]
        mix = CaseMix(systemic_per_effect=1, storm=2, isolated=2)
        corpus = CorpusConfig(merchants=30, events_per_run=8_000, systemic_size=8, storm_size=6)
        gnn = GNNConfig(epochs=10)

    cfg = ExperimentConfig(seeds=tuple(args.seeds), mix=mix, corpus=corpus, gnn=gnn)
    results = run_experiment(cfg)

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m3_results.json").write_text(json.dumps(results, indent=2, default=_json_default))
    print(f"\nResults JSON → {_ARTIFACTS / 'm3_results.json'}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        (_DOCS / "CROSS_MERCHANT_EVALUATION.md").write_text(cross_merchant_md(results))
        print(f"Docs → {_DOCS / 'CROSS_MERCHANT_EVALUATION.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
