import hashlib
import re

from carveout.ingest.normalize import normalize_ws, sha256_text, slugify


def core_hash(text: str) -> str:
    """The core engine's normalisation, verbatim from the coordinator's contract."""
    return hashlib.sha256(re.sub(r"\s+", " ", text).strip().encode("utf-8")).hexdigest()


def test_nbsp_tabs_newlines_collapse():
    raw = "  A firm\tmust\n\n not\r\n communicate  an invitation  "
    assert normalize_ws(raw) == "A firm must not communicate an invitation"


def test_hash_byte_identical_to_core():
    samples = [
        "",
        "   ",
        "plain text",
        " lead and trail ",
        "tabs\tand\nnewlines\r\nand\x0bvertical\x0cfeeds",
        "unit sep\x1fand \x1c file sep",
        "“curly” — dashes – and ‘quotes’ (narrow nbsp)",
    ]
    for s in samples:
        assert sha256_text(s) == core_hash(s), repr(s)


def test_hash_ignores_whitespace_only_differences():
    assert sha256_text("a  b\nc") == sha256_text(" a b c ")
    assert sha256_text("a b") != sha256_text("ab")


def test_slugify():
    assert slugify("17 CFR 275.206(4)-1") == "17-CFR-275.206-4-1"
    assert slugify("COBS 4") == "COBS-4"
