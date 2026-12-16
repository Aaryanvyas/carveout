from typing import get_args

import pytest

from carveout.corpus import (
    Corpus,
    CorpusError,
    MarkerKind,
    read_jsonl,
    split_marker_ref,
    write_jsonl,
)
from carveout.provenance import canonical_json, decision_id, normalise_text, text_sha256

from .conftest import FIXTURE_CORPUS, provision


def test_normalise_and_hash():
    assert normalise_text("  a\n\tb   c  d ") == "a b c d"
    assert text_sha256("a  b") == text_sha256(" a\nb ")
    assert text_sha256("a b") != text_sha256("ab")


def test_canonical_json_and_decision_id():
    assert canonical_json({"b": 1, "a": "é"}) == '{"a":"é","b":1}'
    rec = {"x": 1, "decided_at": "t1"}
    assert decision_id(rec) == decision_id({"x": 1, "decided_at": "t2", "decision_id": "z"})


def test_roundtrip(tmp_path):
    p = provision("t:1", "Do X unless Y.", markers=[("m1", "unless", "unless Y")], extra="kept")
    write_jsonl(tmp_path / "src" / "doc.jsonl", [p])
    (back,) = read_jsonl(tmp_path / "src" / "doc.jsonl")
    assert back == p and back.model_extra["extra"] == "kept"
    assert back.marker("m1").span == (5, 13) and back.marker("m9") is None
    assert back.marker_refs() == ["t:1#m1"]
    c = Corpus.load(["src/doc", "src/missing"], [tmp_path / "nope", tmp_path])
    assert "t:1" in c and c.sha256_of("t:1") == p.sha256 and c.doc_of("t:1") == "src/doc"
    assert c.missing_docs == ["src/missing"] and c.sha256_of("t:2") is None


def test_bad_jsonl(tmp_path):
    f = tmp_path / "bad.jsonl"
    f.write_text('{"id": "x"}\n')
    with pytest.raises(CorpusError, match=r"bad\.jsonl:1"):
        read_jsonl(f)
    f.write_text("\n{not json\n")
    with pytest.raises(CorpusError, match=r"bad\.jsonl:2"):
        read_jsonl(f)


def test_duplicates_and_hidden_text():
    c = Corpus.from_provisions([provision("t:1"), provision("t:1")])
    assert c.duplicates == ["t:1"]
    assert provision("t:1", "", store_text=False).computed_sha256() is None


def test_split_marker_ref():
    assert split_marker_ref("fca:COBS 4.12A.13R#m1") == ("fca:COBS 4.12A.13R", "m1")
    for bad in ("nohash", "#m1", "x#"):
        with pytest.raises(ValueError):
            split_marker_ref(bad)


def test_fixture_corpus_is_flagged_and_consistent():
    paraphrase = FIXTURE_CORPUS.parents[2] / "packs" / "uk-crypto-promotions" / "paraphrase"
    files = sorted(FIXTURE_CORPUS.rglob("*.jsonl")) + sorted(paraphrase.rglob("*.jsonl"))
    assert files
    for f in files:
        for p in read_jsonl(f):
            assert p.licence == "fixture-paraphrase"
            assert p.sha256 == p.computed_sha256()
            for m in p.exception_markers:
                assert p.text[m.span[0] : m.span[1]] == m.text


def test_marker_kinds_match_the_detector():
    from carveout.ingest.markers import MARKER_KINDS

    assert get_args(MarkerKind) == MARKER_KINDS
