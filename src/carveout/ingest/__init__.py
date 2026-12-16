"""Ingestion pipeline: source connectors, segmenter and exception-marker detector.

The pipeline lives in lexcore (``lexcore.ingest``), vendored in ``vendor/lexcore``. This package
keeps the historical import paths: ``carveout.ingest.<module>`` is ``lexcore.ingest.<module>``
(the same module object), so ``from carveout.ingest.sources import ecfr`` keeps working.

Public API::

    from carveout.ingest import ingest, write_corpus
    provisions = ingest("ecfr", "17 CFR 240.15l-1")          # list of SPEC provision dicts
    write_corpus(provisions, "corpus/ecfr/17-CFR-240.15l-1.jsonl")

CLI: ``carveout ingest <source> <doc> [--as-of YYYY-MM-DD]`` (or ``python -m carveout.ingest``).
New documents belong in lexcore: ingest there, then re-sync the snapshot
(``scripts/sync_lexcore.py``).
"""

from __future__ import annotations

import importlib
import importlib.abc
import importlib.util
import sys

from lexcore.ingest import (
    MARKER_KINDS,
    SOURCES,
    corpus_path,
    detect_markers,
    doc_slug,
    ingest,
    last_meta,
    normalize_ws,
    read_corpus,
    sha256_text,
    write_corpus,
)

_PREFIX = __name__ + "."
_TARGET = "lexcore.ingest."


class _AliasFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Resolve ``carveout.ingest.X`` to the module ``lexcore.ingest.X`` (lazily, on import)."""

    def __init__(self) -> None:
        self._specs: dict = {}

    def find_spec(self, fullname, path=None, target=None):
        if not fullname.startswith(_PREFIX) or fullname == _PREFIX + "__main__":
            return None
        if importlib.util.find_spec(_TARGET + fullname[len(_PREFIX) :]) is None:
            return None
        return importlib.util.spec_from_loader(fullname, self)

    def create_module(self, spec):
        module = importlib.import_module(_TARGET + spec.name[len(_PREFIX) :])
        self._specs[spec.name] = module.__spec__
        return module

    def exec_module(self, module):
        # the import system has just set ``__spec__`` to the alias spec: put the real one back,
        # so the module's own relative imports keep resolving inside lexcore.ingest
        module.__spec__ = self._specs.pop(module.__spec__.name, module.__spec__)


if not any(isinstance(f, _AliasFinder) for f in sys.meta_path):
    sys.meta_path.insert(0, _AliasFinder())

__all__ = [
    "MARKER_KINDS",
    "SOURCES",
    "corpus_path",
    "detect_markers",
    "doc_slug",
    "ingest",
    "last_meta",
    "normalize_ws",
    "read_corpus",
    "sha256_text",
    "write_corpus",
]
