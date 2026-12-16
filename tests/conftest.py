from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from carveout.corpus import Corpus, ExceptionMarker, Provision
from carveout.dsl import pack_from_data
from carveout.model import Pack
from carveout.provenance import text_sha256

REPO = Path(__file__).resolve().parents[1]
PACKS = REPO / "packs"
FIXTURE_CORPUS = REPO / "tests" / "fixtures" / "corpus"


def provision(
    pid: str, text: str = "Some provision text.", markers: list[tuple] = (), **kw: Any
) -> Provision:
    ms = []
    for mid, kind, mtext in markers:
        start = text.index(mtext) if mtext in text else 0
        ms.append(
            ExceptionMarker(marker_id=mid, kind=kind, span=(start, start + len(mtext)), text=mtext)
        )
    fields = dict(
        id=pid,
        source="test",
        doc="T",
        kind="rule",
        text=text,
        sha256=text_sha256(text),
        exception_markers=ms,
        licence="test",
    )
    fields.update(kw)
    return Provision(**fields)


DEFAULT_FACTS = {
    "a": {"type": "bool"},
    "b": {"type": "bool"},
    "c": {"type": "bool"},
    "k": {"type": "enum", "values": ["x", "y", "z"]},
    "n": {"type": "int"},
}


def make_pack(
    rules: list[dict[str, Any]],
    *,
    facts: dict | None = None,
    scope: Any = None,
    provisions: list[Provision] | None = None,
    scenarios: list[dict] | None = None,
    shared_exceptions: list[dict] = (),
    delegates: dict[str, Pack | None] | None = None,
    **header: Any,
) -> Pack:
    provs = provisions if provisions is not None else [provision("t:1"), provision("t:2")]
    h = {
        "pack": "test",
        "version": "0",
        "title": "Test pack",
        "facts": facts if facts is not None else DEFAULT_FACTS,
    }
    if scope is not None:
        h["scope"] = scope
    h.update(header)
    return pack_from_data(
        h,
        rules,
        scenarios or [],
        corpus=Corpus.from_provisions(provs),
        shared_exceptions=shared_exceptions,
        delegates=delegates,
    )


def rule(rid: str = "r1", applies: Any = "a", violated: Any = "b", **kw: Any) -> dict[str, Any]:
    d = {"id": rid, "title": rid, "cites": ["t:1"], "applies": applies, "violated": violated}
    d.update(kw)
    return d


@pytest.fixture
def uk_pack():
    from carveout.dsl import load_pack

    return load_pack(PACKS / "uk-crypto-promotions")
