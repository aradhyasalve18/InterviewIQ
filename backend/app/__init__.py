import sys
from pathlib import Path

_root = str(Path(__file__).resolve().parents[1])   # backend/ must be importable for ml_common and inference
if _root not in sys.path:
    sys.path.insert(0, _root)
