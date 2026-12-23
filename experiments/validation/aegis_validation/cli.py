"""M7 validation entry point: end-to-end scenario, cross-engine benchmark,
performance, docs, and the JSON the console reads.

Examples:
    python -m aegis_validation.cli --e2e --quick
    python -m aegis_validation.cli --all --write-docs
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

from . import _bootstrap  # noqa: F401
from .benchmark import run_benchmark
from .e2e import run_e2e
from .perf import run_perf
from .report import benchmark_md, deployment_md, e2e_md

_REPO_ROOT = _bootstrap.REPO_ROOT
_DOCS = _REPO_ROOT / "docs" / "experiments"
_ARTIFACTS = Path(__file__).resolve().parents[1] / ".artifacts"
_FRONTEND_DATA = _REPO_ROOT / "frontend" / "public" / "data"


def _sanitize(o):
    if isinstance(o, dict):
        return {k: _sanitize(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_sanitize(v) for v in o]
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return _sanitize(o.tolist())
    return o


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="AEGIS Nexus M7 validation + console data")
    p.add_argument("--e2e", action="store_true")
    p.add_argument("--benchmark", action="store_true")
    p.add_argument("--perf", action="store_true")
    p.add_argument("--all", action="store_true")
    p.add_argument("--quick", action="store_true")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--write-docs", action="store_true")
    args = p.parse_args(argv)
    if args.all or not (args.e2e or args.benchmark or args.perf):
        args.e2e = args.benchmark = args.perf = True

    report: dict = {}
    if args.e2e:
        report["e2e"] = _sanitize(run_e2e(args.seed))
    if args.perf:
        report["perf"] = _sanitize(run_perf())
    if args.benchmark:
        report["benchmark"] = _sanitize(run_benchmark(quick=args.quick))

    _ARTIFACTS.mkdir(exist_ok=True)
    (_ARTIFACTS / "m7_validation.json").write_text(json.dumps(report, indent=2))
    print(f"\nResults JSON → {_ARTIFACTS / 'm7_validation.json'}")

    # The console reads a copy from the frontend's public dir.
    _FRONTEND_DATA.mkdir(parents=True, exist_ok=True)
    (_FRONTEND_DATA / "validation_report.json").write_text(json.dumps(report, indent=2))
    print(f"Console data → {_FRONTEND_DATA / 'validation_report.json'}")

    if args.write_docs:
        _DOCS.mkdir(parents=True, exist_ok=True)
        if "e2e" in report:
            (_DOCS / "E2E_SCENARIO.md").write_text(e2e_md(report["e2e"]))
            print(f"Docs → {_DOCS / 'E2E_SCENARIO.md'}")
        if "benchmark" in report and "perf" in report:
            (_DOCS / "BENCHMARK_RESULTS.md").write_text(benchmark_md(report["benchmark"], report["perf"]))
            print(f"Docs → {_DOCS / 'BENCHMARK_RESULTS.md'}")
        (_REPO_ROOT / "docs" / "DEPLOYMENT.md").write_text(deployment_md())
        print(f"Docs → {_REPO_ROOT / 'docs' / 'DEPLOYMENT.md'}")
    else:
        print("(docs not written; pass --write-docs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
