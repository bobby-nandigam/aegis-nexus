"""Put all five engine packages and the M1 simulator on sys.path so one process
can import them. Each engine's own bootstrap then finds its paths already set."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _p in ("ai/representation", "ai/temporal_graph", "ai/investigation",
           "ai/world_model", "ai/memory", "services/simulation-engine"):
    full = _REPO_ROOT / _p
    if str(full) not in sys.path:
        sys.path.insert(0, str(full))

REPO_ROOT = _REPO_ROOT
