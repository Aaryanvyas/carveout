import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[2] / "src"

try:
    import carveout.ingest  # noqa: F401  (installed with the core package)
except ImportError:  # pragma: no cover - running from a checkout without an install
    sys.path.insert(0, str(SRC))
