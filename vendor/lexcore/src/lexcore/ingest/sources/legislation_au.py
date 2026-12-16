"""Federal Register of Legislation connector (Australian Commonwealth law; CC BY 4.0).

Findings (2026-12-16):

* The Register's terms of use (``https://www.legislation.gov.au/terms-of-use``) put all content,
  except the Coat of Arms and material noted otherwise, under Creative Commons Attribution 4.0
  International, and prescribe the attribution: "Sourced from the Federal Register of Legislation
  at [full date of download]. For the latest information on Australian Government law please go
  to https://www.legislation.gov.au." (unchanged content), or "Based on content from ..." (changed
  content). The corpus keeps the words unchanged (it splits a section into provisions and
  normalises whitespace), so it uses the first form; the date is the latest download date of the
  pinned text (``corpus/MANIFEST.json`` derives it from ``retrieved_at``).
* The Register's OData API (``https://api.prod.legislation.gov.au/v1/``) answers without a key.
  ``versions/Find(titleId='<id>',asAtSpecification='Latest')`` gives the current compilation (its
  ``start`` date is the provision ``as_of``) and ``documents/find(...format='Epub'...)`` returns
  the compilation as an EPUB, whose XHTML (one file per volume) keeps the drafting styles of the
  Word original (``ActHead5`` section headings, ``subsection``, ``paragraph``, ``paragraphsub``,
  ``notetext`` ...). No XML of the text is offered, so the EPUB is the text source.
* ``api.prod.legislation.gov.au`` has no robots.txt (404: nothing disallowed). The website's
  robots.txt asks for a 10-second crawl delay; the connector does not fetch the website.

Docs are ``<title id>/section/<n>`` (``C2004A00818/section/911A``); ids follow the Register's own
URIs, ``legislation-au:C2004A00818/section/911A(2)(a)(i)``. Notes ("Note 1: ...") are kept as
their own provisions, ``...911A(1)[note:1]``, ``kind`` ``guidance``; a ``Definition`` paragraph is
``...911A(6)[def:information-service]``, ``kind`` ``definition``. Penalties and table rows stay in
the text of the provision they belong to.
"""

from __future__ import annotations

import io
import re
import zipfile
from datetime import date

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit
from ..normalize import normalize_ws

LICENCE = "CC-BY-4.0"
API = "https://api.prod.legislation.gov.au/v1"
SITE = "https://www.legislation.gov.au"
ATTRIBUTION_TEMPLATE = (
    "Sourced from the Federal Register of Legislation at {date}. For the latest information on "
    "Australian Government law please go to https://www.legislation.gov.au. "
    "Licensed under CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/)."
)

# Drafting style -> depth of a labelled unit below the section.
_DEPTH = {"subsection": 1, "paragraph": 2, "paragraphsub": 3, "paragraphsub-sub": 4}
# Unlabelled continuation text, by the depth it continues.
_CONT = {"subsection2": 1, "Penalty": 1, "Tabletext": None, "Tablea": None, "TableHeading": None}
# Notes, and the deepest unit each belongs to (a "notetext" follows its subsection, a
# "noteToPara" its paragraph).
_NOTE = {"notetext": 1, "notemargin": 1, "noteToPara": 2}
_NOTE_CONT = ("notepara",)
_LABEL = re.compile(r"^\(\s*([0-9]+[A-Z]*|[a-z]{1,2}|[ivxlc]+[a-z]?)\s*\)\s*")


def parse_doc(doc: str) -> tuple[str, str]:
    m = re.fullmatch(r"\s*([CF][0-9]{4}[A-Z][0-9]{5})/section/([0-9]+[A-Z]*)\s*", doc)
    if not m:
        raise ValueError(f"expected a doc like 'C2004A00818/section/911A', got {doc!r}")
    return m.group(1), m.group(2)


def _clean(el) -> str:
    return normalize_ws(el.text_content().replace("\xa0", " "))


def _heading_section(el) -> str | None:
    no = el.xpath('.//span[@class="CharSectno"]')
    return _clean(no[0]) if no else None


def _slug(s: str) -> str:
    return re.sub(r"[^0-9a-z]+", "-", s.lower()).strip("-")


def find_section(xhtml: str, section: str):
    """The ``<p>`` elements of one section, its heading element first; None if absent."""
    from lxml import html as lhtml

    if f'<span class="CharSectno">{section}</span>' not in xhtml:
        return None
    page = lhtml.fromstring(xhtml.encode("utf-8"))
    paras = page.xpath("//body//p")
    out = None
    for p in paras:
        cls = p.get("class", "")
        if out is None:
            if cls == "ActHead5" and _heading_section(p) == section:
                out = [p]
            continue
        if cls.startswith("ActHead") or cls.startswith("TOC"):
            break
        out.append(p)
    return out


def segment_section(paras, title: str, section: str, source_url: str) -> list[Draft]:
    head = _clean(paras[0])
    heading = head[len(section) :].strip() if head.startswith(section) else head
    prefix = f"legislation-au:{title}/section/{section}"
    root = Draft(
        id=prefix,
        path=[f"section/{section}"],
        kind="rule",
        heading=heading,
        text="",
        source_url=source_url,
        headings=[heading],
    )
    drafts = [root]
    texts: dict[str, list[str]] = {root.id: []}
    stack: list[tuple[int, Draft]] = [(0, root)]
    sub_heading = ""
    in_def: Draft | None = None
    notes: dict[str, int] = {}
    last_note: Draft | None = None

    def new(parent: Draft, part: str, kind: str, heading: str) -> Draft:
        d = Draft(
            id=parent.id + part,
            path=[*parent.path, part],
            kind=kind,
            heading=heading or parent.heading,
            text="",
            source_url=source_url,
            headings=[heading, *parent.headings] if heading else list(parent.headings),
        )
        drafts.append(d)
        texts[d.id] = []
        return d

    for p in paras[1:]:
        cls = p.get("class", "")
        txt = _clean(p)
        if not txt:
            continue
        if cls == "SubsectionHead":
            sub_heading = txt
            continue
        if cls in _NOTE:
            parent = next(d for depth, d in reversed(stack) if depth <= _NOTE[cls])
            m = re.match(r"^Note(?:\s+(\d+))?\s*:\s*", txt)
            n = m.group(1) if m and m.group(1) else str(notes.get(parent.id, 0) + 1)
            notes[parent.id] = int(n) if n.isdigit() else notes.get(parent.id, 0) + 1
            last_note = new(parent, f"[note:{n}]", "guidance", "")
            texts[last_note.id].append(txt)
            continue
        if cls in _NOTE_CONT and last_note is not None:
            texts[last_note.id].append(txt)
            continue
        last_note = None
        if cls == "Definition":
            while len(stack) > 1 and stack[-1][0] > 1:
                stack.pop()
            parent = stack[-1][1]
            term = p.xpath('.//span[contains(@style, "font-weight:bold")]')
            key = _slug(_clean(term[0])) if term else str(len(drafts))
            in_def = new(parent, f"[def:{key}]", "definition", "")
            texts[in_def.id].append(txt)
            stack.append((2, in_def))
            continue
        lm = _LABEL.match(txt)
        if cls in _DEPTH and lm:
            depth = _DEPTH[cls]
            if cls == "subsection":
                in_def = None
            elif in_def is not None:
                depth += 1  # the paragraphs of a definition sit below it
            while stack[-1][0] >= depth:
                stack.pop()
            parent = stack[-1][1]
            own = sub_heading if cls == "subsection" else ""
            sub_heading = ""
            kind = "definition" if in_def is not None else "rule"
            d = new(parent, f"({lm.group(1)})", kind, own)
            texts[d.id].append(txt[lm.end() :])
            stack.append((depth, d))
            continue
        # unlabelled text continues the open unit at its depth (or the innermost one)
        depth = _DEPTH.get(cls, _CONT.get(cls))
        if depth is not None:
            if in_def is not None and cls != "subsection2":
                depth += 1
            while len(stack) > 1 and stack[-1][0] > depth:
                stack.pop()
        texts[stack[-1][1].id].append(txt)
    for d in drafts:
        d.text = " ".join(texts[d.id])
    return drafts


# -- cross-references ----------------------------------------------------------------------

_CHAIN = r"(?:\((?:[0-9]+[A-Z]*|[a-z]{1,2}|[ivxlc]+[a-z]?)\))+"
_REF = re.compile(
    r"\b(?:sub)?(?:section|paragraph|subparagraph)s?\s+(?P<sec>[0-9]+[A-Z]*)?(?P<c>" + _CHAIN + r")"
)


class LegislationAuResolver(Resolver):
    """References within the Act: "subsection 1311(1)", "paragraph (2)(b)", "subsection (6)"."""

    def __init__(self, title: str, section: str, known=()):
        super().__init__(known)
        self.title = title
        self.section = section

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits = []
        for m in _REF.finditer(text):
            after = text[m.end() : m.end() + 30]
            if re.match(r"\s+of\s+(?:the|that)\s+[A-Z]", after):
                continue  # another Act ("subsection 13.3(3) of the Criminal Code")
            chain = m.group("c")
            if not m.group("sec") and not chain[1].isdigit() and len(draft.path) > 1:
                chain = draft.path[1] + chain  # "paragraph (b)" inside subsection (2)
            sec = m.group("sec") or self.section
            hits.append(
                RefHit(m.start(), m.end(), (f"legislation-au:{self.title}/section/{sec}{chain}",))
            )
        return hits


# -- fetching ------------------------------------------------------------------------------


def epub_sections(epub: bytes) -> list[str]:
    """The XHTML documents of an EPUB, in volume order."""
    z = zipfile.ZipFile(io.BytesIO(epub))
    names = [n for n in z.namelist() if n.lower().endswith((".html", ".xhtml", ".htm"))]

    def key(n: str):
        m = re.search(r"document_(\d+)", n)
        return (int(m.group(1)) if m else 0, n)

    return [z.read(n).decode("utf-8", errors="replace") for n in sorted(names, key=key)]


def parse_section_xhtml(
    xhtml: str,
    title: str,
    section: str,
    as_of: str,
    source_url: str = "",
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> tuple[list[dict], DocMeta]:
    """Parse one section out of a compilation's XHTML (offline entry point used by the tests)."""
    paras = find_section(xhtml, section)
    if not paras:
        raise LookupError(f"{title}: no section {section} in the compilation")
    drafts = segment_section(paras, title, section, source_url)
    meta = DocMeta(
        source="legislation-au",
        doc=f"{title}/section/{section}",
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
        notes=[f"content from {source_url}"] if source_url else [],
    )
    return finalize(drafts, meta, LegislationAuResolver(title, section)), meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    import json

    title, section = parse_doc(doc)
    ver = json.loads(
        fetcher.get(
            f"{API}/versions/Find(titleId='{title}',asAtSpecification='Latest')",
            accept="application/json",
        ).text
    )
    start = ver["start"][:10]
    if as_of is not None and as_of.isoformat() < start:
        raise LookupError(
            f"{doc}: the connector reads the latest compilation ({start}); no version as of {as_of}"
        )
    epub = fetcher.get(
        f"{API}/documents/find(titleId='{title}',asAtSpecification='Latest',type='Primary',"
        "format='Epub',uniqueTypeNumber=0,volumeNumber=0,rectificationVersionNumber=0)",
        accept="application/epub+zip",
    )
    source_url = f"{SITE}/{title}/{start}/text"
    for xhtml in epub_sections(epub.content):
        if f'<span class="CharSectno">{section}</span>' in xhtml:
            return parse_section_xhtml(xhtml, title, section, start, source_url, epub.retrieved_at)
    raise LookupError(f"{doc}: section not found in the {start} compilation")
