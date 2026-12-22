"""Make the M2 package (aegis_repr) importable without installing it.

M3 reuses M2's segmentation and behavioural features for anomaly scoring. The M2
code lives in a sibling engine directory; add it to sys.path once.
"""
from __future__ import annotations

import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[3]
for _p in (_REPO_ROOT / "ai" / "representation",            # aegis_repr
           _REPO_ROOT / "services" / "simulation-engine"):  # aegis_sim
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))
