"""United States Code connector (GovInfo's official US Code editions; public domain).

Findings (2026-12-16):

* ``uscode.house.gov`` (the Office of the Law Revision Counsel site) answers our descriptive
  User-Agent with HTTP 404 for every page, including ``/robots.txt``, so it is not used.
* GovInfo publishes each annual edition of the Code (the official, GPO-printed text) as one HTML
  file per section, e.g.
  ``https://www.govinfo.gov/content/pkg/USCODE-2024-title15/html/USCODE-2024-title15-chap2A-subchapI-sec77e.htm``.
  ``govinfo.gov/robots.txt`` permits ``/content/`` and ``/link/``. Its link service
  ``/link/uscode/<title>/<section>?link-type=html[&year=YYYY]`` redirects to the section page of
  the most recent (or the given) edition, so the connector needs no chapter/subchapter lookup.
  The USLM XML link redirects to an error page, so the HTML is the source.
* The page carries ``currentthrough:YYYYMMDD`` (the last law the edition includes); that date is
  the provision ``as_of``.

Only the statutory text (``<!-- field-start:statute -->``) is ingested; source credits, notes and
footnotes are editorial and skipped (footnote call-outs inside the text are dropped). Hierarchy:
``h4.subsection-head`` "(a) Heading" opens a subsection (``*-head`` classes for deeper levels
open those levels); a ``p.statutory-body[-Nem]`` paragraph starting with a label "(1)" opens a
provision at depth N+1; an unlabelled paragraph continues the open provision at that depth.

Ids: ``uscode:15-USC-77e`` (section), ``uscode:15-USC-77e(a)``, ``uscode:15-USC-77e(a)(1)``, the
form eCFR cross-references to the Securities Act already use (``ecfr.EcfrResolver``).
"""

from __future__ import annotations

import re
from datetime import date

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit

LICENCE = "public-domain"
LINK_URL = "https://www.govinfo.gov/link/uscode/{title}/{section}?link-type=html"

# Depth of the GPO "*-head" heading classes.
_HEAD_DEPTH = {
    "subsection-head": 1,
    "paragraph-head": 2,
    "subparagraph-head": 3,
    "clause-head": 4,
    "subclause-head": 5,
    "item-head": 6,
    "subitem-head": 7,
}
_LABEL = re.compile(r"^\(\s*([A-Za-z]{1,4}|\d{1,3}[A-Za-z]?)\s*\)\s*")


def parse_doc(doc: str) -> tuple[str, str]:
    m = re.fullmatch(r"\s*(\d+)\s*U\.?\s*S\.?\s*C\.?\s*(?:§+\s*)?([\w\-]+)\s*", doc, re.I)
    if not m:
        raise ValueError(f"expected a US Code doc like '15 USC 77e', got {doc!r}")
    return m.group(1), m.group(2)


def id_prefix(title: str, section: str) -> str:
    return f"uscode:{title}-USC-{section}"


def _as_of(html: str) -> str:
    m = re.search(r"currentthrough:(\d{4})(\d{2})(\d{2})", html)
    if not m:
        raise ValueError("US Code page has no currentthrough date")
    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"


def _clean(el) -> str:
    for sup in el.xpath(".//sup"):  # footnote call-outs
        sup.drop_tree()
    return " ".join(el.text_content().split())


def segment_section(html: str, title: str, source_url: str) -> tuple[list[Draft], str]:
    """Drafts for one section page, and the section number."""
    from lxml import html as lhtml

    page = lhtml.fromstring(html)
    head = page.xpath('//h3[contains(@class, "section-head")]')
    if not head:
        raise ValueError("US Code page has no section heading")
    head_text = _clean(head[0])
    m = re.match(r"^§+\s*([\w\-]+)\.\s*(.*)$", head_text)
    if not m:
        raise ValueError(f"unexpected section heading {head_text!r}")
    section, sec_heading = m.group(1), m.group(2).rstrip(".").strip()
    prefix = id_prefix(title, section)
    root = Draft(
        id=prefix,
        path=[section],
        kind="rule",
        heading=sec_heading,
        text="",
        source_url=source_url,
        headings=[sec_heading],
    )
    drafts = [root]
    texts: dict[str, list[str]] = {root.id: []}
    stack: list[tuple[int, Draft]] = [(0, root)]  # (depth, draft), depth strictly increasing

    def open_level(depth: int, label: str, heading: str) -> Draft:
        while stack[-1][0] >= depth:
            stack.pop()
        parent = stack[-1][1]
        d = Draft(
            id=parent.id + f"({label})",
            path=[*parent.path, f"({label})"],
            kind="rule",
            heading=heading,
            text="",
            source_url=source_url,
            headings=[heading, *parent.headings] if heading else list(parent.headings),
        )
        drafts.append(d)
        texts[d.id] = []
        stack.append((depth, d))
        return d

    statute = re.findall(
        r"<!--\s*field-start:statute\s*-->(.*?)<!--\s*field-end:statute\s*-->", html, re.S
    )
    for chunk in statute:
        for el in lhtml.fragments_fromstring(chunk):
            if not isinstance(el.tag, str):
                continue
            cls = el.get("class", "")
            txt = _clean(el)
            if not txt:
                continue
            if el.tag.startswith("h") and cls in _HEAD_DEPTH:
                lm = _LABEL.match(txt)
                if lm:
                    open_level(_HEAD_DEPTH[cls], lm.group(1), txt[lm.end() :].rstrip(".").strip())
                continue
            if el.tag != "p" or not cls.startswith("statutory-body"):
                continue
            em = re.search(r"(\d+)em", cls)
            depth = int(em.group(1)) + 1 if em else 1
            lm = _LABEL.match(txt)
            if lm:
                d = open_level(depth, lm.group(1), "")
                texts[d.id].append(txt[lm.end() :])
            else:
                while len(stack) > 1 and stack[-1][0] > depth:
                    stack.pop()
                texts[stack[-1][1].id].append(txt)
    for d in drafts:
        d.text = " ".join(texts[d.id])
    return drafts, section


# -- cross-references ----------------------------------------------------------------------

_CHAIN = r"(?:\([A-Za-z0-9]{1,4}\))*"
_SEC_LIST = re.compile(
    r"\b[Ss]ections?\s+(?P<list>[\w.\-–]*\d[\w.\-–]*?" + _CHAIN + r"(?:(?:,\s*|\s+(?:and|or)\s+)"
    r"(?:section\s+)?[\w.\-–]*\d[\w.\-–]*?" + _CHAIN + r")*)\s+of\s+"
    r"(?:(?P<this>this\s+title)|title\s+(?P<t>\d+)(?P<cfr>,?\s+Code\s+of\s+Federal\s+Regulations)?)"
)
_ITEM = re.compile(r"(?:section\s+)?(?P<n>[\w.\-–]*\d[\w.\-–]*?)(?P<c>" + _CHAIN + r")(?=,|\s|$)")
_SUBSEC = re.compile(r"\b(?:sub)?(?:section|paragraph)s?\s+(?P<c>(?:\([A-Za-z0-9]{1,4}\))+)")


class UscodeResolver(Resolver):
    def __init__(self, title: str, section: str, known=()):
        super().__init__(known)
        self.title = title
        self.prefix = id_prefix(title, section)

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        taken: list[tuple[int, int]] = []
        for m in _SEC_LIST.finditer(text):
            title = self.title if m.group("this") else m.group("t")
            ids = []
            for it in _ITEM.finditer(m.group("list")):
                n = it.group("n").replace("–", "-")
                if m.group("cfr"):
                    ids.append(f"ecfr:{title}-CFR-{n}{it.group('c')}")
                else:
                    ids.append(id_prefix(title, n) + it.group("c"))
            if ids:
                hits.append(RefHit(m.start(), m.end(), tuple(ids)))
                taken.append(m.span())
        for m in _SUBSEC.finditer(text):
            if any(s <= m.start() < e for s, e in taken):
                continue
            # "subsection (b)(2)" without "of section ..." points inside this section
            after = text[m.end() : m.end() + 12]
            if re.match(r"\s+of\s+section", after):
                continue
            hits.append(RefHit(m.start(), m.end(), (self.prefix + m.group("c"),)))
        hits.sort(key=lambda h: h.start)
        return hits


# -- fetching ------------------------------------------------------------------------------


def parse_section_html(
    html: bytes | str,
    title: str,
    source_url: str = "",
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> tuple[list[dict], DocMeta]:
    """Parse one saved GovInfo section page (also the offline entry point used by tests)."""
    if isinstance(html, bytes):
        html = html.decode("utf-8", errors="replace")
    drafts, section = segment_section(html, title, source_url)
    meta = DocMeta(
        source="uscode",
        doc=f"{title} USC {section}",
        as_of=_as_of(html),
        retrieved_at=retrieved_at,
        licence=LICENCE,
        notes=[f"content from {source_url}"] if source_url else [],
    )
    return finalize(drafts, meta, UscodeResolver(title, section)), meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    title, section = parse_doc(doc)
    url = LINK_URL.format(title=title, section=section)
    if as_of is None:
        resp = fetcher.get(url, accept="text/html")
    else:
        # The edition of year Y is current through early Y+1, so it cannot be current through a
        # date in Y: take the newest earlier edition whose currentthrough is not after as_of.
        resp = None
        for year in range(as_of.year - 1, as_of.year - 4, -1):
            cand = fetcher.get(f"{url}&year={year}", accept="text/html")
            if _as_of(cand.text) <= as_of.isoformat():
                resp = cand
                break
        if resp is None:
            raise LookupError(f"no US Code edition of {doc} current through {as_of} or earlier")
    if "field-start:statute" not in resp.text:
        raise LookupError(f"{resp.final_url} is not a US Code section page")
    return parse_section_html(resp.content, title, resp.final_url, resp.retrieved_at)
