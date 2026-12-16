"""lexcore ingestion pipeline: source connectors, segmenter and exception-marker detector.

Public API::

    from lexcore.ingest import ingest, write_corpus
    provisions = ingest("ecfr", "17 CFR 240.15l-1")          # list of SEMANTICS.md provision dicts
    write_corpus(provisions, "corpus/ecfr/17-CFR-240.15l-1.jsonl")

CLI: ``python -m lexcore.ingest <source> <doc> [--as-of YYYY-MM-DD]`` (see ``__main__``),
``python -m lexcore.ingest.diff OLD NEW`` and ``python -m lexcore.ingest.eval``.
"""

from .core import SOURCES, corpus_path, doc_slug, ingest, last_meta, read_corpus, write_corpus
from .markers import MARKER_KINDS, detect_markers
from .normalize import normalize_ws, sha256_text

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
