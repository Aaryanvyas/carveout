"""Hong Kong e-Legislation connector (HKSAR ordinances from the DATA.GOV.HK open data).

Findings (2026-12-16):

* ``elegislation.gov.hk`` is a JavaScript application. The Department of Justice publishes the
  current legislation as HKLM XML (``http://www.xml.gov.hk/schemas/hklm/1.0``) in bulk ZIPs on
  DATA.GOV.HK (dataset ``hk-doj-hkel-legislation-current``), one ZIP per language and chapter
  range, e.g. ``https://resource.data.one.gov.hk/doj/data/hkel_c_leg_cap_301_cap_600_en.zip``
  (560 MB). The server honours HTTP ``Range``, so the connector reads the ZIP's central
  directory and then the one chapter's member (Cap. 571 is about 0.5 MB compressed), never the
  whole archive. ``resource.data.one.gov.hk`` has no robots.txt (404: nothing disallowed).
* Terms: the DATA.GOV.HK Terms and Conditions of Use (``https://data.gov.hk/en/terms-and-conditions``)
  allow anyone "to browse, download, distribute, reproduce, hyperlink to, and print the Data for
  both commercial and non-commercial purposes on a free-of-charge basis on condition that" the
  user identifies the source, acknowledges the Government's (and the providing organisation's)
  ownership of the intellectual property rights in the Data, indemnifies them against claims
  arising from the use, and gives proper attribution to the Government, the providing
  organisations and DATA.GOV.HK. The corpus attribution says all of that. Only verified copies on
  HKeL have legal status (Legislation Publication Ordinance, Cap. 614); the corpus copy is not one.
* The member file name carries the version date (``cap_571_20261116000000_en_c.xml``); it is the
  provision ``as_of``. Versions marked ``status="pending"`` (not yet in operation) are skipped.

English and Chinese are equally authentic (Official Languages Ordinance, Cap. 5): both are pinned,
as separate documents with ``lang`` ``en`` and ``zh-Hant``, both ``authoritative``. The carve-out
marker detector's triggers are English, so Chinese documents carry (almost) no markers of their
own; a formalisation citing them accounts for their carve-outs through the English version.

Docs: ``en/cap571/section/114``, ``zh-Hant/cap571/section/114``; ids
``hkel:en/cap571/section/114(4)(b)(ii)``. Source notes ("(Amended 23 of 2012 s. 3)") and
editorial notes are skipped; a definition (``def``) is ``...section/1[def:AssociatedPerson]``.
"""

from __future__ import annotations

import re
import struct
import zlib
from datetime import date

from lxml import etree

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit
from ..normalize import normalize_ws

LICENCE = "DATA.GOV.HK-terms"
BASE = "https://resource.data.one.gov.hk/doj/data"
SITE = "https://www.elegislation.gov.hk"
NS = "{http://www.xml.gov.hk/schemas/hklm/1.0}"
ATTRIBUTION = (
    "Source: Department of Justice, Hong Kong e-Legislation (HKeL), via DATA.GOV.HK "
    "(https://data.gov.hk/). Intellectual property rights in the Data belong to the "
    "Government of the Hong Kong Special Administrative Region. Reproduced under the "
    "DATA.GOV.HK Terms and Conditions of Use; not a verified copy (Legislation Publication "
    "Ordinance, Cap. 614)."
)
LANGS = {"en": "en", "zh-Hant": "zh-Hant"}
_LEVELS = ("subsection", "paragraph", "subparagraph", "clause", "subclause")
_STRUCT = (*_LEVELS, "def")
_SKIP = ("num", "heading", "sourceNote", "editorialNote", "crossHeading", "marker")


def local(tag) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def parse_doc(doc: str) -> tuple[str, str, str]:
    """``en/cap571/section/114`` -> (lang, chapter, section)."""
    m = re.fullmatch(r"\s*(en|zh-Hant)/cap([0-9]+[A-Z]{0,2})/section/([0-9]+[A-Z]{0,3})\s*", doc)
    if not m:
        raise ValueError(f"expected a doc like 'en/cap571/section/114', got {doc!r}")
    return m.group(1), m.group(2), m.group(3)


def zip_url(lang: str, chapter: str) -> str:
    n = int(re.match(r"\d+", chapter).group(0))
    part = "1_cap_300" if n <= 300 else "301_cap_600" if n <= 600 else "601_cap_end"
    return f"{BASE}/hkel_c_leg_cap_{part}_{lang}.zip"


def member_pattern(lang: str, chapter: str) -> re.Pattern:
    return re.compile(
        rf"^cap_{re.escape(chapter)}_{re.escape(lang)}_c[\\/]cap_{re.escape(chapter)}_"
        rf"(\d{{8}})\d{{6}}_{re.escape(lang)}_c\.xml$"
    )


# -- text --------------------------------------------------------------------------------------


def _inline(el) -> str:
    out = [el.text or ""]
    for ch in el:
        name = local(ch.tag)
        if name and name not in _SKIP and name not in _STRUCT:
            out.append(_inline(ch))
        out.append(ch.tail or "")
    return "".join(out)


def _own_text(el) -> str:
    parts = []
    for ch in el:
        name = local(ch.tag)
        if not name or name in _SKIP or name in _STRUCT:
            continue
        parts.append(_inline(ch))
    return normalize_ws(" ".join(parts))


def _operational(el) -> bool:
    return el.get("status") != "pending"


def segment_section(sec, prefix: str, number: str, source_url: str) -> list[Draft]:
    h = sec.find(f"{NS}heading")
    heading = normalize_ws(_inline(h)) if h is not None else ""
    root = Draft(
        id=prefix,
        path=[f"section/{number}"],
        kind="rule",
        heading=heading,
        text=_own_text(sec),
        source_url=source_url,
        headings=[heading] if heading else [],
    )
    drafts = [root]

    def walk(el, parent: Draft) -> None:
        for ch in el:
            name = local(ch.tag)
            if name not in _STRUCT or not _operational(ch):
                continue
            if name == "def":
                part, kind = f"[def:{ch.get('name') or len(drafts)}]", "definition"
            else:
                num = ch.find(f"{NS}num")
                label = (num.get("value") if num is not None else None) or ch.get("name") or ""
                part = f"({label})"
                kind = "definition" if parent.kind == "definition" else "rule"
            d = Draft(
                id=parent.id + part,
                path=[*parent.path, part],
                kind=kind,
                heading=parent.heading,
                text=_own_text(ch),
                source_url=source_url,
                headings=list(parent.headings),
            )
            drafts.append(d)
            walk(ch, d)

    walk(sec, root)
    return drafts


# -- cross-references (English) ----------------------------------------------------------------

_CHAIN = r"(?:\([0-9]+[A-Z]{0,2}\)|\([a-z]{1,3}\))+"
_REF = re.compile(
    r"\b(?:sub)?(?:section|paragraph)s?\s+(?P<sec>[0-9]+[A-Z]{0,3})?(?P<c>" + _CHAIN + r")?"
    r"(?P<more>(?:(?:,\s*|\s+(?:or|and)\s+)(?:\([0-9]+[A-Z]{0,2}\)|\([a-z]{1,3}\))+)*)"
)
_ITEM = re.compile(_CHAIN)


class HkelResolver(Resolver):
    """ "subsection (1)", "subsections (2), (5) and (6)", "section 116" (same Ordinance)."""

    def __init__(self, lang: str, chapter: str, section: str, known=()):
        super().__init__(known)
        self.base = f"hkel:{lang}/cap{chapter}/section/"
        self.section = section

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits = []
        for m in _REF.finditer(text):
            if not m.group("sec") and not m.group("c"):
                continue
            after = text[m.end() : m.end() + 40]
            if re.match(r"\s+of\s+the\s+[A-Z]", after) or re.match(r"\s*of\s+Schedule", after):
                continue  # another Ordinance, or a Schedule
            sec = m.group("sec") or self.section
            first = m.group("c") or ""
            head = re.match(r"\([0-9]+[A-Z]{0,2}\)", first)
            chains = [first]
            for it in _ITEM.finditer(m.group("more") or ""):
                c = it.group(0)
                # "subsection (6)(a) and (b)": a bare letter continues the first chain's parent
                chains.append(head.group(0) + c if head and c[1].isalpha() else c)
            ids = tuple(dict.fromkeys(self.base + sec + c for c in chains))
            hits.append(RefHit(m.start(), m.end(), ids))
        return hits


# -- ZIP member access by HTTP range -----------------------------------------------------------


def _range(fetcher, url: str, spec: str):
    return fetcher.get(url, accept="application/zip", headers={"Range": f"bytes={spec}"})


def central_directory(fetcher, url: str) -> list[tuple[str, int, int, int]]:
    """(name, method, compressed size, local header offset) of every member."""
    tail = _range(fetcher, url, "-65536").content
    i = tail.rfind(b"PK\x05\x06")
    if i < 0:
        raise ValueError(f"{url}: no end of central directory in the last 64 KiB")
    n, size, off = struct.unpack("<HII", tail[i + 10 : i + 20])
    if 0xFFFFFFFF in (size, off) or n == 0xFFFF:
        j = tail.rfind(b"PK\x06\x06")
        n, size, off = struct.unpack("<QQQ", tail[j + 32 : j + 56])
    cd = _range(fetcher, url, f"{off}-{off + size - 1}").content
    out, p = [], 0
    while p + 46 <= len(cd) and cd[p : p + 4] == b"PK\x01\x02":
        (method,) = struct.unpack("<H", cd[p + 10 : p + 12])
        (csize,) = struct.unpack("<I", cd[p + 20 : p + 24])
        fnl, exl, cml = struct.unpack("<HHH", cd[p + 28 : p + 34])
        (lho,) = struct.unpack("<I", cd[p + 42 : p + 46])
        name = cd[p + 46 : p + 46 + fnl].decode("utf-8", errors="replace")
        out.append((name, method, csize, lho))
        p += 46 + fnl + exl + cml
    return out


def read_member(fetcher, url: str, method: int, csize: int, lho: int) -> tuple[bytes, str]:
    """The member's bytes, and when they were retrieved."""
    resp = _range(fetcher, url, f"{lho}-{lho + 30 + 1024 + csize - 1}")
    blob = resp.content
    if blob[:4] != b"PK\x03\x04":
        raise ValueError(f"{url}: no local file header at {lho}")
    fnl, exl = struct.unpack("<HH", blob[26:30])
    data = blob[30 + fnl + exl : 30 + fnl + exl + csize]
    if len(data) < csize:
        raise ValueError(f"{url}: member at {lho} is truncated")
    if method == 0:
        return data, resp.retrieved_at
    if method == 8:
        return zlib.decompress(data, -15), resp.retrieved_at
    raise ValueError(f"{url}: unsupported compression method {method}")


# -- parsing and fetching ----------------------------------------------------------------------


def parse_chapter_xml(
    xml: bytes,
    doc: str,
    as_of: str,
    source_url: str = "",
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> tuple[list[dict], DocMeta]:
    """Parse one chapter's HKLM XML and keep the section ``doc`` names (offline entry point)."""
    lang, chapter, number = parse_doc(doc)
    root = etree.fromstring(xml)
    secs = [
        s for s in root.iter(f"{NS}section") if s.get("name") == f"s{number}" and _operational(s)
    ]
    if len(secs) != 1:
        raise LookupError(f"{doc}: expected one operational section {number}, found {len(secs)}")
    norm = f"{lang}/cap{chapter}/section/{number}"
    prefix = f"hkel:{norm}"
    drafts = segment_section(secs[0], prefix, number, source_url)
    meta = DocMeta(
        source="hkel",
        doc=norm,
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
        attribution=ATTRIBUTION,
        notes=[f"content from {source_url}"] if source_url else [],
    )
    resolver = HkelResolver(lang, chapter, number) if lang == "en" else Resolver()
    provs = finalize(drafts, meta, resolver)
    if lang != "en":
        for p in provs:
            p["lang"] = lang
    return provs, meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    lang, chapter, _ = parse_doc(doc)
    url = zip_url(lang, chapter)
    pat = member_pattern(lang, chapter)
    found = [(m, e) for e in central_directory(fetcher, url) if (m := pat.match(e[0]))]
    if not found:
        raise LookupError(f"{doc}: no Cap. {chapter} member in {url}")
    m, (name, method, csize, lho) = max(found, key=lambda x: x[0].group(1))
    version = f"{m.group(1)[:4]}-{m.group(1)[4:6]}-{m.group(1)[6:8]}"
    if as_of is not None and as_of.isoformat() < version:
        raise LookupError(f"{doc}: only the current version ({version}) is published as open data")
    xml, retrieved_at = read_member(fetcher, url, method, csize, lho)
    source_url = f"{SITE}/hk/cap{chapter}!{lang}"
    provs, meta = parse_chapter_xml(xml, doc, version, source_url, retrieved_at)
    meta.notes.append(f"text from {url} member {name}")
    return provs, meta
