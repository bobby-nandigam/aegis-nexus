"""Make the M2/M3 packages and the simulator importable without installing them."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _p in (_REPO_ROOT / "ai" / "representation",            # aegis_repr
           _REPO_ROOT / "ai" / "temporal_graph",            # aegis_graph
           _REPO_ROOT / "services" / "simulation-engine"):  # aegis_sim
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
