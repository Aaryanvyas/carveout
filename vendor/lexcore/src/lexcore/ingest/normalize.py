"""Text normalisation and hashing shared by every connector.

SEMANTICS.md: ``sha256`` is the hex digest of the UTF-8 text after whitespace normalisation
(collapse runs of whitespace to one space, strip), implemented exactly as the core engine does:
``re.sub(r"\\s+", " ", text).strip()`` with Unicode ``\\s`` (so NBSP, tabs and newlines collapse).
"""

from __future__ import annotations

import hashlib
import re

__all__ = ["normalize_ws", "sha256_text", "short_hash", "slugify"]


_WS = re.compile(r"\s+")


def normalize_ws(text: str) -> str:
    r"""Collapse every run of whitespace to a single space and strip both ends.

    Byte-identical to the core engine's ``re.sub(r"\s+", " ", text).strip()``."""
    return _WS.sub(" ", text).strip()


def sha256_text(text: str) -> str:
    """SEMANTICS.md provision hash: sha256 of the whitespace-normalised UTF-8 text."""
    return hashlib.sha256(normalize_ws(text).encode("utf-8")).hexdigest()


def short_hash(*parts: str, length: int = 10) -> str:
    """Stable short digest of several strings (unit-separator joined)."""
    joined = "\x1f".join(parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:length]


_SLUG_BAD = re.compile(r"[^A-Za-z0-9.]+")


def slugify(doc: str) -> str:
    """File-system-safe slug.

    '17 CFR 275.206(4)-1' -> '17-CFR-275.206-4-1', 'COBS 4' -> 'COBS-4'."""
    return _SLUG_BAD.sub("-", doc.strip()).strip("-")
