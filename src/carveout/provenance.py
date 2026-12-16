"""Hashing helpers: provision text hashes, pack digests and content-addressed decision ids."""

from __future__ import annotations

import json
from typing import Any

# The provision hash rule is lexcore's (vendored in vendor/lexcore); every consumer shares it.
from lexcore.hashing import normalise_text, sha256_hex, text_sha256

__all__ = [
    "canonical_json",
    "decision_id",
    "digest",
    "normalise_text",
    "pack_digest",
    "sha256_hex",
    "text_sha256",
]


def canonical_json(obj: Any) -> str:
    """Canonical JSON: sorted keys, no insignificant whitespace, UTF-8 (not ASCII-escaped)."""
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def digest(obj: Any) -> str:
    return sha256_hex(canonical_json(obj))


def pack_digest(pack: Any) -> str:
    """Digest of everything in a pack that can change a decision: the header (facts, scope,
    citations) and every rule (sorted by id, shared exceptions expanded), the corpus hashes of
    everything cited, and the digests of delegated packs.
    Scenarios and YAML formatting/comments are not included."""
    corpus = pack.corpus_index
    cited: dict[str, str | None] = {}
    for r in pack.rules:
        for c in r.all_cites():
            cited[c] = corpus.sha256_of(c) if corpus is not None else None
    for c in pack.scope_cites:
        cited[c] = corpus.sha256_of(c) if corpus is not None else None
    payload = {
        "header": pack.header_raw(),
        "rules": sorted((r.to_raw() for r in pack.rules), key=lambda d: d["id"]),
        "cited": cited,
    }
    delegates = getattr(pack, "delegates", None) or {}
    if delegates:  # a delegated pack's content can change this pack's decisions
        payload["delegates"] = {
            k: (pack_digest(v) if v is not None else None) for k, v in sorted(delegates.items())
        }
    return digest(payload)


def decision_id(record: dict[str, Any]) -> str:
    """Content address of a decision record: sha256 of the canonical JSON of the record without
    ``decided_at`` (and without ``decision_id`` itself)."""
    body = {k: v for k, v in record.items() if k not in ("decided_at", "decision_id")}
    return digest(body)
