"""Justice Canada connector (consolidated federal Acts and regulations; OGL-Canada 2.0).

Findings (2026-12-16):

* ``laws-lois.justice.gc.ca`` answers scripted clients with HTTP 403, so it is not used.
* The Department of Justice publishes the same consolidations as XML in the public GitHub
  repository ``justicecanada/laws-lois-xml`` (``eng/acts/<code>.xml``,
  ``eng/regulations/<code>.xml``, ``fra/lois/<code>.xml``, ``fra/reglements/<code>.xml``). Its
  ``LICENSE.md`` names the Open Government Licence - Canada, whose version 2.0 lets anyone
  "Copy, modify, publish, translate, adapt, distribute or otherwise use the Information in any
  medium, mode or format for any lawful purpose", with the attribution statement "Contains
  information licensed under the Open Government Licence – Canada." The Reproduction of Federal
  Law Order (SI/97-5) adds that anyone may reproduce enactments and consolidations "without
  charge or request for permission ... provided due diligence is exercised in ensuring the
  accuracy of the materials reproduced and the reproduction is not represented as an official
  version". The corpus copy is therefore not an official version, and says so in its attribution.
* The files are fetched from ``raw.githubusercontent.com`` (no robots.txt: nothing disallowed).
  One file holds a whole Act (the Bank Act is 3.4 MB); the connector keeps one section.

English and French are equally authoritative, so both are pinned, as separate documents with
``lang`` ``en`` and ``fr`` and ``authoritative: true``. The carve-out marker detector's trigger
phrases are English (it catches a few French ones, such as "exception faite"), so a French
document may lack markers its English twin has: a formalisation citing the French text accounts
for its carve-outs through the English version, and says so in an observation.

Docs and ids follow the repository paths: ``eng/acts/B-1.01/section/413`` and
``fra/lois/B-1.01/article/413``; provisions ``justice-ca:eng/acts/B-1.01/section/413(1)(a)``.
French labels (``a)``) are written in the English form (``(a)``) in ids. ``as_of`` is the
consolidation's point-in-time date (``lims:pit-date``).

Only enacted text is kept: marginal notes become headings, historical notes (amendment
citations) are editorial and skipped, ``[Repealed, ...]`` stays as the text of a repealed unit,
and formulas are kept in line. A ``Definition`` becomes its own provision,
``...section/2(1)[def:bank]``, ``kind`` ``definition``.
"""

from __future__ import annotations

import re
from datetime import date

from lxml import etree

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit
from ..normalize import normalize_ws

LICENCE = "OGL-Canada-2.0"
REPO_RAW = "https://raw.githubusercontent.com/justicecanada/laws-lois-xml/main"
LIMS = "{http://justice.gc.ca/lims}"
ATTRIBUTION = (
    "Contains information licensed under the Open Government Licence – Canada "
    "(Department of Justice Canada, justicecanada/laws-lois-xml). Reproduced under the "
    "Reproduction of Federal Law Order (SI/97-5); not an official version."
)

# repository directory -> (language, unit word in ids)
_DIRS = {
    ("eng", "acts"): ("en", "section"),
    ("eng", "regulations"): ("en", "section"),
    ("fra", "lois"): ("fr", "article"),
    ("fra", "reglements"): ("fr", "article"),
}
# Structural elements below a section, with their depth.
_LEVELS = {"Subsection": 1, "Paragraph": 2, "Subparagraph": 3, "Clause": 4, "Subclause": 5}
_STRUCT = (*_LEVELS, "Definition")
# Children that are not enacted text of their parent.
_SKIP = ("Label", "MarginalNote", "HistoricalNote", "Footnote", "FootnoteRef", "Note")


def parse_doc(doc: str) -> tuple[str, str, str, str, str]:
    """``eng/acts/B-1.01/section/413`` -> (lang dir, type dir, code, unit, section)."""
    m = re.fullmatch(
        r"\s*(eng|fra)/(acts|regulations|lois|reglements)/([^/\s]+)/(section|article)/"
        r"([0-9]+(?:\.[0-9]+)*)\s*",
        doc,
    )
    if not m or (m.group(1), m.group(2)) not in _DIRS:
        raise ValueError(
            "expected a doc like 'eng/acts/B-1.01/section/413' or "
            f"'fra/lois/B-1.01/article/413', got {doc!r}"
        )
    unit = _DIRS[(m.group(1), m.group(2))][1]
    if m.group(4) != unit:
        raise ValueError(f"{doc!r}: use '{unit}' for {m.group(1)}/{m.group(2)}")
    return m.group(1), m.group(2), m.group(3), unit, m.group(5)


def xml_url(lang_dir: str, type_dir: str, code: str) -> str:
    return f"{REPO_RAW}/{lang_dir}/{type_dir}/{code}.xml"


def norm_label(label: str) -> str:
    """``(1)``, ``(a)``, French ``a)`` -> ``(1)``, ``(a)``, ``(a)``."""
    s = " ".join(label.split())
    if not s.startswith("("):
        s = "(" + s
    if not s.endswith(")"):
        s += ")"
    return s


def _text(el) -> str:
    """Enacted text of ``el``'s own (non-structural) content, in document order."""
    parts: list[str] = []
    for ch in el:
        if not isinstance(ch.tag, str) or ch.tag in _SKIP or ch.tag in _STRUCT:
            continue
        parts.append(_inline(ch))
    return normalize_ws(" ".join(parts))


# Elements that run on inside a sentence; any other child (a formula part, a continued
# paragraph, a table cell) is a block and is separated from its neighbours by a space.
_RUN_ON = (
    "XRefExternal",
    "XRefInternal",
    "DefinedTermEn",
    "DefinedTermFr",
    "DefinitionRef",
    "Emphasis",
    "Language",
    "Repealed",
    "Sup",
    "Sub",
)


def _inline(el) -> str:
    out = [el.text or ""]
    for ch in el:
        if isinstance(ch.tag, str) and ch.tag not in _SKIP and ch.tag not in _STRUCT:
            inner = _inline(ch)
            out.append(inner if ch.tag in _RUN_ON else f" {inner} ")
        out.append(ch.tail or "")
    return "".join(out)


def _slug(s: str) -> str:
    return re.sub(r"[^0-9a-zà-ÿ]+", "-", s.lower()).strip("-")


def segment_section(sec, prefix: str, unit: str, source_url: str) -> list[Draft]:
    label = (sec.findtext("Label") or "").strip()
    heading = (
        normalize_ws(_inline(sec.find("MarginalNote")))
        if sec.find("MarginalNote") is not None
        else ""
    )
    root = Draft(
        id=prefix,
        path=[f"{unit}/{label}"],
        kind="rule",
        heading=heading,
        text=_text(sec),
        source_url=source_url,
        headings=[heading] if heading else [],
    )
    drafts = [root]

    def walk(el, parent: Draft) -> None:
        for ch in el:
            if not isinstance(ch.tag, str) or ch.tag not in _STRUCT:
                continue
            mn = ch.find("MarginalNote")
            own = normalize_ws(_inline(mn)) if mn is not None else ""
            if ch.tag == "Definition":
                term = ch.find(".//DefinedTermEn")
                if term is None:
                    term = ch.find(".//DefinedTermFr")
                key = _slug(_inline(term)) if term is not None else str(len(drafts))
                part, kind = f"[def:{key}]", "definition"
            else:
                part, kind = norm_label(ch.findtext("Label") or ""), "rule"
            d = Draft(
                id=parent.id + part,
                path=[*parent.path, part],
                kind=kind,
                heading=own or parent.heading,
                text=_text(ch),
                source_url=source_url,
                headings=[own, *parent.headings] if own else list(parent.headings),
            )
            drafts.append(d)
            walk(ch, d)

    walk(sec, root)
    return drafts


# -- cross-references ----------------------------------------------------------------------

_CHAIN = r"(?:\([0-9]+(?:\.[0-9]+)?\)|\([a-z]{1,4}(?:\.[0-9]+)?\))+"
_REF = re.compile(
    r"\b(?:sub)?(?:section|paragraph|subparagraph|clause)s?\s+(?P<c>" + _CHAIN + r")"
    r"(?P<more>(?:(?:,\s*|\s+(?:or|and|to)\s+)" + _CHAIN + r")*)"
)
_CHAIN_ITEM = re.compile(_CHAIN)


class JusticeCaResolver(Resolver):
    """English in-section references: "subsection (3)", "paragraph (1)(b) or (c)"."""

    def __init__(self, prefix: str, known=()):
        super().__init__(known)
        self.prefix = prefix

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        for m in _REF.finditer(text):
            after = text[m.end() : m.end() + 20]
            if re.match(r"\s+of\s+(?:th(?:at|e)|this)\s+(?!section)", after):
                continue  # "subsection 26.03(1) of that Act": another instrument
            first = m.group("c")
            ids = [self.prefix + first]
            head = re.match(r"(\([^)]*\))", first)
            for it in _CHAIN_ITEM.finditer(m.group("more") or ""):
                c = it.group(0)
                # "paragraph (1)(b) or (c)": a bare letter continues the first chain's parent
                if head and len(re.findall(r"\(", c)) == 1 and not c[1].isdigit():
                    c = head.group(1) + c
                ids.append(self.prefix + c)
            ids = [i for i in ids if not self.known or i in self.known] or ids[:1]
            hits.append(RefHit(m.start(), m.end(), tuple(dict.fromkeys(ids))))
        return hits


# -- fetching ------------------------------------------------------------------------------


def parse_act_xml(
    xml: bytes,
    doc: str,
    source_url: str = "",
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> tuple[list[dict], DocMeta]:
    """Parse one Justice Canada XML file and keep the section ``doc`` names (offline entry point
    used by the tests)."""
    lang_dir, type_dir, code, unit, label = parse_doc(doc)
    lang = _DIRS[(lang_dir, type_dir)][0]
    root = etree.fromstring(xml)
    pit = root.get(f"{LIMS}pit-date") or root.get(f"{LIMS}current-date")
    if not pit:
        raise ValueError(f"{doc}: no lims:pit-date on the root element")
    body = root.find("Body")
    if body is None:
        raise ValueError(f"{doc}: no Body element")
    secs = [
        s
        for s in body.iter("Section")
        if s.get("type") != "amending" and (s.findtext("Label") or "").strip() == label
    ]
    if len(secs) != 1:
        raise LookupError(f"{doc}: expected one section {label}, found {len(secs)}")
    norm_doc = f"{lang_dir}/{type_dir}/{code}/{unit}/{label}"
    prefix = f"justice-ca:{norm_doc}"
    drafts = segment_section(secs[0], prefix, unit, source_url)
    meta = DocMeta(
        source="justice-ca",
        doc=norm_doc,
        as_of=pit[:10],
        retrieved_at=retrieved_at,
        licence=LICENCE,
        attribution=ATTRIBUTION,
        notes=[f"content from {source_url}"] if source_url else [],
    )
    resolver = JusticeCaResolver(prefix) if lang == "en" else Resolver()
    provs = finalize(drafts, meta, resolver)
    if lang != "en":
        for p in provs:
            p["lang"] = lang
    return provs, meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    """The current consolidation. ``as_of`` is accepted only if it is not earlier than the
    consolidation's point-in-time date: the repository holds the current version only."""
    lang_dir, type_dir, code, _, _ = parse_doc(doc)
    url = xml_url(lang_dir, type_dir, code)
    resp = fetcher.get(url, accept="application/xml")
    provs, meta = parse_act_xml(resp.content, doc, resp.final_url, resp.retrieved_at)
    if as_of is not None and as_of.isoformat() < meta.as_of:
        raise LookupError(
            f"{doc}: only the current consolidation ({meta.as_of}) is published as XML; "
            f"no version as of {as_of}"
        )
    return provs, meta
