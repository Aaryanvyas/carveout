"""lexcore: financial regulation pinned to verbatim source text, formalised in Lean 4.

Python side: the corpus model and loaders (``lexcore.corpus``), the hash rule
(``lexcore.hashing``), verification (``lexcore.verify``), the source connectors and fetchers
(``lexcore.ingest``), drift checks (``lexcore.drift``) and the Lean corpus generator
(``lexcore.leangen``). See README.md and SEMANTICS.md.
"""

__version__ = "0.1.0"

from .corpus import (
    Corpus,
    CorpusError,
    ExceptionMarker,
    Provision,
    default_corpus_dir,
    read_jsonl,
    split_marker_ref,
    write_jsonl,
)
from .hashing import normalise_text, text_sha256

__all__ = [
    "Corpus",
    "CorpusError",
    "ExceptionMarker",
    "Provision",
    "__version__",
    "default_corpus_dir",
    "normalise_text",
    "read_jsonl",
    "split_marker_ref",
    "text_sha256",
    "write_jsonl",
]
