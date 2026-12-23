"""AEGIS Nexus — M7: product interface + validation.

A single-process harness that can import all five engine packages (M2 repr, M3
graph, M4 investigation, M5 world-model/decision, M6 memory) over one superset
virtualenv, plus:

  * `e2e.py`       — one incident driven through every engine, recording the
                     ACTUAL output of each (exported to JSON for the console).
  * `benchmark.py` — runs each engine's experiment and collects the real
                     ablation #1–#6 results into one summary.
  * `perf.py`      — reproducible throughput / latency measurements.

No fabricated numbers; every figure traces to a run on this machine.
"""
from __future__ import annotations

__all__ = ["__version__"]
__version__ = "0.7.0"
