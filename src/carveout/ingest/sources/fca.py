"""FCA Handbook connector (status: online fetch blocked; licence unclear -> ``store_text: false``).

Findings (2026-12-14):

* ``handbook.fca.org.uk`` is an Angular single-page app; every URL (including ``/robots.txt``)
  returns the same JS shell. Its data backend, ``https://api.prod.handbook.fca.org.uk`` (endpoints
  such as ``/Handbook/GetAllProvisionBySection/{id}``), rejects requests that lack the SPA's
  WebAssembly request signature (``403 Invalid request``). Reproducing that signature would be
  circumventing an access control, so we do not.
* The FCA also runs an official "Handbook API" (``https://api.handbook.fca.org.uk``) whose
  OpenAPI document requires authentication; tokens are issued to signed-in Handbook users
  (``/HandbookAPIToken/CreateToken``). With a token we could ingest properly; we have none.
* Reuse: fca.org.uk/legal says Handbook content "can be reproduced and adapted in accordance with
  the Open Government Licence v3.0 and our Handbook Terms and Conditions", but those Terms live
  inside the SPA and could not be read, and the general site terms (3.2.3) forbid circulating
  saved pages. Redistribution of verbatim text is therefore not *clearly* permitted.

So this connector works from a **local export** that a user with legitimate access has saved
(plain text in the Handbook's own layout, e.g. copied from the provision pages). Provisions are
emitted with ``store_text: false``: the committed corpus keeps ids, kinds, sha256, marker spans
and marker ids but no verbatim text. ``hydrate()`` re-attaches text at build time from the same
export and refuses text whose hash differs ("fetch-on-build").

Export format (one file per chapter, e.g. ``COBS-4.txt``)::

    4.12A Promotion of qualifying cryptoassets           <- section heading
    4.12A.13 R                                           <- provision number + status letter
    (1) A firm must ...                                  <- paragraphs (1) > (a) > (i) > (A)
    (a) ...

Ids: ``fca:COBS 4.12A.13R``, ``fca:COBS 4.12A.13R(1)(a)``. Status letters map R/UK/EU -> rule,
G -> guidance, E -> evidential, D/P/C -> other.
"""

from __future__ import annotations

import os
import re
from datetime import date
from pathlib import Path

from ..core import DocMeta, Draft, Resolver, finalize
from ..http import FetchBlocked
from ..markers import RefHit
from ..normalize import sha256_text, slugify
from .ecfr import Level, place_label

LICENCE = "FCA-copyright-check"
SITE = "https://handbook.fca.org.uk/handbook/{sourcebook}{chapter}/{sourcebook}{chapter}s{section}"
STATUS_KIND = {
    "R": "rule",
    "UK": "rule",
    "EU": "rule",
    "G": "guidance",
    "E": "evidential",
    "D": "other",
    "P": "other",
    "C": "other",
}
FCA_RANK = {"num": 0, "alpha": 1, "roman": 2, "ALPHA": 3}
EXPORT_ENV = "CARVEOUT_FCA_EXPORT_DIR"

_PROV = re.compile(
    r"^\s*(?P<num>\d+[A-Z]?\.\d+[A-Z]*\.\d+[A-Z]*)\s*(?P<status>UK|EU|R|G|E|D|P|C)\b\s*(?P<rest>.*)$"
)
_SECTION = re.compile(r"^\s*(?P<num>\d+[A-Z]?\.\d+[A-Z]*)\s+(?P<title>[A-Z].*)$")
_PARA = re.compile(r"^\s*\((?P<lab>[A-Za-z]{1,4}|\d{1,3})\)\s*(?P<rest>.*)$")


def parse_doc(doc: str) -> tuple[str, str]:
    m = re.fullmatch(r"\s*([A-Z]{2,8})\s*[- ]?\s*(\d+[A-Z]?)\s*", doc)
    if not m:
        raise ValueError(f"expected an FCA Handbook chapter like 'COBS 4', got {doc!r}")
    return m.group(1), m.group(2)


def _url(sourcebook: str, number: str) -> str:
    chap, sec = number.split(".")[:2]
    return SITE.format(sourcebook=sourcebook.lower(), chapter=chap, section=sec)


def segment_text(text: str, sourcebook: str, chapter: str) -> list[Draft]:
    drafts: list[Draft] = []
    section_heading = ""
    cur: Draft | None = None
    stack: list[Level] = []
    by_path: dict[tuple[str, ...], Draft] = {}
    lines = [ln.rstrip() for ln in text.splitlines()]
    labelled = [(_PARA.match(ln).group("lab") if _PARA.match(ln) else None) for ln in lines]
    for i, ln in enumerate(lines):
        if not ln.strip():
            continue
        m = _PROV.match(ln)
        if m and m.group("num").split(".")[0] == chapter:
            num, status = m.group("num"), m.group("status")
            pid = f"fca:{sourcebook} {num}{status}"
            cur = Draft(
                id=pid,
                path=[f"{sourcebook} {num}{status}"],
                kind=STATUS_KIND.get(status, "other"),
                heading=section_heading,
                text=m.group("rest").strip(),
                source_url=_url(sourcebook, num),
                headings=[section_heading],
            )
            drafts.append(cur)
            stack, by_path = [], {(): cur}
            continue
        m = _SECTION.match(ln)
        if m and m.group("num").split(".")[0] == chapter and not _PROV.match(ln):
            section_heading = f"{m.group('num')} {m.group('title').strip()}"
            continue
        if cur is None:
            continue
        pm = _PARA.match(ln)
        if pm:
            nxt = next(
                (
                    labelled[j]
                    for j in range(i + 1, len(lines))
                    if labelled[j] or _PROV.match(lines[j])
                ),
                None,
            )
            stack = place_label(
                stack, pm.group("lab"), False, (nxt, False) if nxt else None, FCA_RANK
            )
            path = tuple(f"({lv.label})" for lv in stack)
            parent = by_path.get(path[:-1], by_path[()])
            d = Draft(
                id=by_path[()].id + "".join(path),
                path=by_path[()].path + list(path),
                kind=by_path[()].kind,
                heading=section_heading,
                text=pm.group("rest").strip(),
                source_url=by_path[()].source_url,
                headings=list(parent.headings),
            )
            drafts.append(d)
            by_path[path] = d
            continue
        # continuation line: belongs to the deepest open paragraph (or the provision itself)
        target = by_path.get(tuple(f"({lv.label})" for lv in stack), cur)
        target.text = (target.text + " " + ln.strip()).strip()
    return drafts


class FcaResolver(Resolver):
    def __init__(self, sourcebook: str, known=()):
        super().__init__(known)
        self.sourcebook = sourcebook

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        taken: list[tuple[int, int]] = []
        for m in re.finditer(
            r"\b(?:(?P<sb>[A-Z]{2,8})\s+)?(?P<num>\d+[A-Z]?\.\d+[A-Z]*(?:\.\d+[A-Z]*)?)\s*(?P<st>UK|EU|R|G|E|D)?\b"
            r"(?P<chain>(?:\([A-Za-z0-9]{1,4}\))*)",
            text,
        ):
            if not m.group("sb") and not m.group("st"):
                continue  # a bare "4.12" could be anything (a percentage, a date)
            sb = m.group("sb") or self.sourcebook
            rid = f"fca:{sb} {m.group('num')}{m.group('st') or ''}{m.group('chain')}"
            hits.append(RefHit(m.start(), m.end(), (rid,)))
            taken.append(m.span())
        base = re.match(r"^(fca:[A-Z]+ [\d.A-Z]+?(?:UK|EU|R|G|E|D|P|C))", draft.id)
        if base:
            for m in re.finditer(
                r"\b(?:paragraphs?|sub-paragraphs?)\s+((?:\([A-Za-z0-9]{1,4}\))+)", text
            ):
                if not any(s <= m.start() < e for s, e in taken):
                    hits.append(RefHit(m.start(), m.end(), (base.group(1) + m.group(1),)))
        hits.sort(key=lambda h: h.start)
        return hits


def parse_text(
    text: str, doc: str, as_of: str, retrieved_at: str, *, store_text: bool = False
) -> tuple[list[dict], DocMeta]:
    sourcebook, chapter = parse_doc(doc)
    drafts = segment_text(text, sourcebook, chapter)
    meta = DocMeta(
        source="fca-handbook",
        doc=f"{sourcebook} {chapter}",
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
        store_text=store_text,
        slug=slugify(f"{sourcebook} {chapter}"),
        notes=["from a local export; text withheld (store_text=false) pending FCA reuse terms"],
    )
    return finalize(drafts, meta, FcaResolver(sourcebook)), meta


def hydrate(provisions: list[dict], export_text: str, doc: str) -> list[dict]:
    """Fetch-on-build: fill ``text`` (and marker text) from a local export, verifying sha256.

    Raises ValueError listing every provision whose export text no longer matches the corpus
    hash; those rules must be treated as stale."""
    fresh, _ = parse_text(export_text, doc, "", "", store_text=True)
    by_id = {p["id"]: p for p in fresh}
    stale = []
    out = []
    for p in provisions:
        q = dict(p)
        f = by_id.get(p["id"])
        if f is None or sha256_text(f["text"]) != p["sha256"]:
            stale.append(p["id"])
            continue
        q["text"] = f["text"]
        q["exception_markers"] = [
            dict(mk, text=f["text"][mk["span"][0] : mk["span"][1]]) for mk in p["exception_markers"]
        ]
        out.append(q)
    if stale:
        raise ValueError(f"{len(stale)} FCA provisions changed or missing in export: {stale[:10]}")
    return out


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    sourcebook, chapter = parse_doc(doc)
    export_dir = os.environ.get(EXPORT_ENV)
    if export_dir:
        path = Path(export_dir) / f"{sourcebook}-{chapter}.txt"
        if path.exists():
            stamp = date.fromtimestamp(path.stat().st_mtime).isoformat()
            return parse_text(
                path.read_text(encoding="utf-8"),
                doc,
                (as_of.isoformat() if as_of else stamp),
                f"{stamp}T00:00:00Z",
            )
    raise FetchBlocked(
        "FCA Handbook: handbook.fca.org.uk is a JS app whose backend requires signed "
        "requests, and the "
        "official Handbook API needs a user token. Save the chapter as text and set "
        f"{EXPORT_ENV} (file '{sourcebook}-{chapter}.txt'); see carveout/ingest/sources/fca.py."
    )
