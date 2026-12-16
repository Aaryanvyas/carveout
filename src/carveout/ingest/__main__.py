"""``python -m carveout.ingest <source> <doc> [--as-of YYYY-MM-DD]``: ingest one document.

Runs lexcore's ingester (``lexcore.ingest.__main__``, vendored in ``vendor/lexcore``).

Examples::

    python -m carveout.ingest ecfr "17 CFR 240.15l-1"
    python -m carveout.ingest legislation-uk uksi/2005/1529
    python -m carveout.ingest eurlex 32023R1114
"""

from __future__ import annotations

import sys

from lexcore.ingest.__main__ import main

__all__ = ["main"]

if __name__ == "__main__":
    sys.exit(main())
