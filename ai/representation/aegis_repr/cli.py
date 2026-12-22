"""M2 experiment entry point.

Examples:
    # Fast smoke run (tiny corpus/model, 1 seed), no docs written:
    python -m aegis_repr.cli --quick

    # Full experiment, write MODEL_EVALUATION.md + ABLATION_STUDY.md:
    python -m aegis_repr.cli --write-docs
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from pathlib import Path

from .config import DEFAULT_HELDOUT, CorpusConfig, EvalConfig, ExperimentConfig, ModelConfig
from .experiment import run_experiment
from .report import ablation_study_md, model_evaluation_md

_REPO_ROOT = Path(__file__).resolve().parents[3]
_DOCS = _REPO_ROOT / "docs" / "experiments"
_ARTIFACTS = Path(__file__).resolve().parents[1] / ".artifacts"


def _build_cfg(args, split: str) -> ExperimentConfig:
    corpus = CorpusConfig(merchants=args.merchants, events_per_run=args.events,
                          window_minutes=args.window_minutes)
    model = ModelConfig(epochs=args.epochs, d_model=args.d_model, max_len=args.max_len)
    return ExperimentConfig(
        seeds=tuple(args.seeds), heldout_families=tuple(args.heldout), split=split,
        corpus=corpus, model=model, eval=EvalConfig(knn_k=args.knn_k),
    )


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus M2 representation experiment")
    p.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    p.add_argument("--heldout", nargs="+", default=list(DEFAULT_HELDOUT))
    p.add_argument("--merchants", type=int, default=40)
    p.add_argument("--events", type=int, default=20_000)
    p.add_argument("--window-minutes", type=float, default=120.0)
    p.add_argument("--epochs", type=int, default=8)
    p.add_argument("--d-model", type=int, default=64)
    p.add_argument("--max-len", type=int, default=96)
    p.add_argument("--knn-k", type=int, default=5)
    p.add_argument("--quick", action="store_true", help="tiny fast smoke run")
    p.add_argument("--no-temporal", action="store_true", help="skip the temporal-holdout split")
    p.add_argument("--write-docs", action="store_true", help="write MODEL_EVALUATION.md + ABLATION_STUDY.md")
    args = p.parse_args(argv)

    if args.quick:
        args.seeds = [1]
        args.merchants = 20
        args.events = 4_000
        args.epochs = 2

    primary = run_experiment(_build_cfg(args, "family"))
    temporal = None if args.no_temporal else run_experiment(_build_cfg(args, "temporal"))

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m2_results_family.json").write_text(json.dumps(primary, indent=2, default=_json_default))
    if temporal is not None:
        (_ARTIFACTS / "m2_results_temporal.json").write_text(json.dumps(temporal, indent=2, default=_json_default))
    print(f"\nResults JSON → {_ARTIFACTS}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        (_DOCS / "MODEL_EVALUATION.md").write_text(model_evaluation_md(primary, temporal))
        (_DOCS / "ABLATION_STUDY.md").write_text(ablation_study_md(primary, temporal))
        print(f"Docs → {_DOCS / 'MODEL_EVALUATION.md'}\n       {_DOCS / 'ABLATION_STUDY.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


def _json_default(o):
    if dataclasses.is_dataclass(o):
        return dataclasses.asdict(o)
    raise TypeError(type(o))


if __name__ == "__main__":
    sys.exit(main())
