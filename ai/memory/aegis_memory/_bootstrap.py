"""Make the M2/M3/M4 packages and the M1 simulator importable (same approach as
earlier engines). M6 reuses M4's investigator, M3's case corpus, M2 features."""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _p in (_REPO_ROOT / "ai" / "investigation",             # aegis_investigate
           _REPO_ROOT / "ai" / "temporal_graph",            # aegis_graph
           _REPO_ROOT / "ai" / "representation",            # aegis_repr
           _REPO_ROOT / "services" / "simulation-engine"):  # aegis_sim
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
