"""Provision hashing: the one definition every lexcore consumer must share.

``sha256`` of a provision is the hex digest of the UTF-8 encoding of its text after whitespace
normalisation: ``re.sub(r"\\s+", " ", text).strip()`` with Python's Unicode ``\\s`` (so NBSP, tabs
and newlines collapse). The ingest pipeline (``lexcore.ingest.normalize``) uses the same rule.
"""

from __future__ import annotations

import hashlib
import re

__all__ = ["normalise_text", "sha256_hex", "text_sha256"]

_WS = re.compile(r"\s+")


def normalise_text(text: str) -> str:
    """Collapse runs of whitespace to one space and strip both ends."""
    return _WS.sub(" ", text).strip()


def sha256_hex(data: str | bytes) -> str:
    if isinstance(data, str):
        data = data.encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def text_sha256(text: str) -> str:
    """sha256 of the UTF-8 encoding of the whitespace-normalised provision text."""
    return sha256_hex(normalise_text(text))
