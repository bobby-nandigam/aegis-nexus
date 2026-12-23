"""Make aegis_memory (and, via its bootstrap, M2/M3/M4 + the M1 simulator) importable under pytest."""
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parent
for p in (_ROOT, _ROOT / "tests"):
    if str(p) not in sys.path:
        sys.path.insert(0, str(p))
