"""Corpus of verbatim provisions: JSONL read/write and provision lookup.

The corpus model and its loaders live in lexcore (``lexcore.corpus``), vendored in
``vendor/lexcore``; this module re-exports them under their historical carveout names.

Layout: ``<root>/<source>/<doc>.jsonl``, one provision per line (see SPEC.md). A pack names the
docs it may cite (``corpus: [fca-handbook/COBS-4, ...]``); each doc is looked up in the corpus
roots in order and the first file found is used.
"""

from __future__ import annotations

from lexcore.corpus import (
    Corpus,
    CorpusError,
    ExceptionMarker,
    MarkerKind,
    Provision,
    ProvisionKind,
    read_jsonl,
    split_marker_ref,
    write_jsonl,
)

__all__ = [
    "Corpus",
    "CorpusError",
    "ExceptionMarker",
    "MarkerKind",
    "Provision",
    "ProvisionKind",
    "read_jsonl",
    "split_marker_ref",
    "write_jsonl",
]
