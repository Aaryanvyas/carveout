"""legislation.gov.uk connector (UK primary and secondary legislation; OGL v3.0).

Uses the CLML XML data API (``https://www.legislation.gov.uk/<type>/<year>/<number>[/<part>]/data.xml``,
or ``/<type>/<year>/<number>/<yyyy-mm-dd>/data.xml`` for a point in time). robots.txt asks for a
5-second crawl delay, which the fetcher honours.

Ids follow the site's own URIs: ``legislation-uk:uksi/2005/1529/article/48(2)(a)``,
``legislation-uk:ukpga/2000/8/section/21(2)``,
``legislation-uk:uksi/2005/1529/schedule/1/paragraph/3(1)``.
Where CLML carries extent-specific variants (``<Repeal Extent="E+W+S">`` next to an
``<Addition>``), the text is the Great Britain wording; prospective (not yet in force) changes
are kept alongside the current words, so the text may be a superset of either version.
Entries of definition lists ("In this Order ... “close relative” means ...") become their own
provisions, ``.../article/2(1)[def:close-relative]``, so a rule can cite (and a reviewer can
re-check) one definition without inheriting every other definition's markers.
"""

from __future__ import annotations

import re
from datetime import date

from lxml import etree

from ..core import DocMeta, Draft, Resolver, finalize
from ..markers import RefHit

LICENCE = "OGL-3.0"
BASE = "https://www.legislation.gov.uk"
NS = "{http://www.legislation.gov.uk/namespaces/legislation}"
ATTRIBUTION = "Contains public sector information licensed under the Open Government Licence v3.0."

# What "the Act" means inside a statutory instrument (for cross-reference resolution).
PARENT_ACT = {"uksi/2005/1529": "ukpga/2000/8", "uksi/2001/544": "ukpga/2000/8"}

_LEVELS = ("P1", "P2", "P3", "P4", "P5", "P6", "P7")
_STRUCT = (
    "Part",
    "Chapter",
    "Pblock",
    "PsubBlock",
    "EUPart",
    "EUTitle",
    "EUChapter",
    "EUSection",
    "EUSubsection",
)
_SKIP_INLINE = ("CommentaryRef", "FootnoteRef", "MarginNoteRef")


def local(tag) -> str:
    return (
        tag.split("}", 1)[1]
        if isinstance(tag, str) and "}" in tag
        else (tag if isinstance(tag, str) else "")
    )


_BLOCK = (
    "Text",
    "Para",
    "ListItem",
    "BlockText",
    "P1",
    "P2",
    "P3",
    "P4",
    "P5",
    "P6",
    "P1para",
    "P2para",
    "P3para",
    "P4para",
    "P5para",
    "P6para",
    "Pnumber",
    "OrderedList",
    "UnorderedList",
    "tr",
    "td",
    "th",
)


def text_of(el) -> str:
    """Element text; block elements are space-separated and list items keep their labels."""
    parts: list[str] = []

    def walk(e):
        tag = local(e.tag)
        if tag in _SKIP_INLINE or (tag == "Repeal" and e.get("Extent")):
            # <Repeal Extent="E+W+S">: words repealed/substituted in Great Britain but surviving
            # for N.I.; we keep the GB wording. Other retained repeals (no Extent) are not yet in
            # force, so their words stay (fail-closed: the superset text keeps every carve-out).
            if e.tail and e is not el:
                parts.append(e.tail)
            return
        if tag == "ListItem" and e.get("NumberOverride"):
            parts.append(f" ({e.get('NumberOverride')}) ")
        if e.text:
            parts.append(e.text)
        for ch in e:
            walk(ch)
        if tag in _BLOCK:
            parts.append(" ")
        if e.tail and e is not el:
            parts.append(e.tail)

    walk(el)
    return " ".join("".join(parts).split())


def _doc_path_from_uri(uri: str) -> str:
    m = re.search(r"legislation\.gov\.uk/(?:id/)?(.+)$", uri or "")
    # point-in-time URIs end in /YYYY-MM-DD; the date is a version, not part of the id
    return re.sub(r"/\d{4}-\d{2}-\d{2}$", "", m.group(1).rstrip("/")) if m else ""


def _slug_term(term: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "-", term.lower()).strip("-")
    return s[:60] or "term"


class _Builder:
    def __init__(self, doc_root: str, as_of: str):
        self.doc_root = doc_root  # e.g. "uksi/2005/1529"
        self.as_of = as_of
        self.drafts: list[Draft] = []
        self.ids: set[str] = set()

    def add(self, d: Draft) -> Draft:
        base, n = d.id, 1
        while d.id in self.ids:
            n += 1
            d.id = f"{base}[{n}]"
        self.ids.add(d.id)
        self.drafts.append(d)
        return d

    # structural containers ---------------------------------------------------------------
    def walk(self, el, headings: list[str]) -> None:
        for ch in el:
            tag = local(ch.tag)
            if tag in _STRUCT or tag in (
                "Schedule",
                "ScheduleBody",
                "Schedules",
                "Body",
                "Primary",
                "Secondary",
                "Appendix",
            ):
                hs = headings
                num = ch.find(f"{NS}Number")
                title = ch.find(f"{NS}Title")
                if title is None:
                    tb = ch.find(f"{NS}TitleBlock")
                    title = tb.find(f"{NS}Title") if tb is not None else None
                label = " ".join(
                    x
                    for x in (
                        text_of(num) if num is not None else "",
                        text_of(title) if title is not None else "",
                    )
                    if x
                ).strip()
                if label:
                    hs = [label, *headings]
                self.walk(ch, hs)
            elif tag == "P1group":
                title = ch.find(f"{NS}Title")
                t = text_of(title) if title is not None else ""
                hs = ([t] if t else []) + headings
                for p1 in ch:
                    if local(p1.tag) == "P1" or local(p1.tag) in ("P", "P2", "P3"):
                        self.level(p1, None, hs, t)
            elif tag == "P1":
                self.level(ch, None, headings, "")
            elif tag in (
                "Commentaries",
                "Metadata",
                "Contents",
                "Resources",
                "Footnotes",
                "MarginNotes",
                "PrimaryPrelims",
                "SecondaryPrelims",
                "ExplanatoryNotes",
                "SignedSection",
                "EarlierOrders",
            ):
                continue
            else:
                self.walk(ch, headings)

    # numbered provisions ------------------------------------------------------------------
    def level(self, el, parent: Draft | None, headings: list[str], heading: str) -> Draft | None:
        tag = local(el.tag)
        pnum_el = el.find(f"{NS}Pnumber")
        pnum = text_of(pnum_el) if pnum_el is not None else ""
        if pnum_el is not None and not pnum and "".join(pnum_el.itertext()).strip():
            return (
                None  # the whole provision is old wording substituted elsewhere (extent-specific)
            )
        uri = el.get("DocumentURI") or ""
        if parent is None:
            path0 = _doc_path_from_uri(uri)
            if not path0:
                eid = el.get("id") or f"p-{pnum}"
                path0 = f"{self.doc_root}/{eid.replace('-', '/')}"
            pid = f"legislation-uk:{path0}"
            path = [path0.split(f"{self.doc_root}/", 1)[-1] if path0 != self.doc_root else path0]
        else:
            label = f"({pnum})" if pnum else f"[{tag.lower()}]"
            pid = parent.id + label
            path = [*parent.path, label]
        url = (
            (BASE + "/" + _doc_path_from_uri(uri))
            if uri
            else (parent.source_url if parent else BASE)
        )
        d = self.add(
            Draft(
                id=pid,
                path=path,
                kind="rule",
                heading=heading or (parent.heading if parent else ""),
                text="",
                source_url=url,
                headings=list(headings),
            )
        )
        if parent is not None and parent.kind == "definition":
            d.kind = "definition"
        else:
            own = (
                text_of(el.find(f"{NS}{tag}para")) if el.find(f"{NS}{tag}para") is not None else ""
            )
            first = own[:200]
            if el.find(f"{NS}{tag}para/{NS}Text/{NS}Term") is not None and re.search(
                r"\b(?:means|has the meaning|includes)\b", first
            ):
                d.kind = "definition"
        texts: list[str] = []
        for ch in el:
            ctag = local(ch.tag)
            if ctag == "Pnumber":
                continue
            if (ctag.endswith("para") and ctag[:-4] in _LEVELS) or ctag == "P1para":
                self.para(ch, d, texts, headings)
            elif ctag in _LEVELS or ctag == "P":
                self.level(ch, d, headings, "")
            elif ctag == "Title":
                continue
            else:
                t = text_of(ch)
                if t:
                    texts.append(t)
        d.text = " ".join(texts)
        if re.search(r"\b(?:means|has the meaning|includes|is to be read as)\b", d.text) and (
            el.find(f".//{NS}Term") is not None
        ):
            d.kind = "definition"
        if any(re.search(r"\binterpretation\b|\bdefinitions?\b", h, re.I) for h in headings[:1]):
            d.kind = "definition"
        if parent is not None and parent.kind == "definition":
            d.kind = "definition"
        return d

    def para(self, para, d: Draft, texts: list[str], headings: list[str]) -> None:
        for ch in para:
            tag = local(ch.tag)
            if tag in _LEVELS or tag == "P":
                self.level(ch, d, headings, "")
            elif tag in ("UnorderedList", "OrderedList") and (
                ch.get("Class") == "Definition" or self._is_definition_list(ch)
            ):
                for item in ch:
                    if local(item.tag) != "ListItem":
                        continue
                    t = text_of(item)
                    if not t:
                        continue
                    term_el = item.find(f".//{NS}Term")
                    term = text_of(term_el) if term_el is not None else ""
                    if not term:
                        m = re.match(r"\s*[“\"]([^”\"]{1,80})[”\"]", t)
                        term = m.group(1) if m else ""
                    if not term:
                        texts.append(t)
                        continue
                    self.add(
                        Draft(
                            id=f"{d.id}[def:{_slug_term(term)}]",
                            path=[*d.path, f"def:{_slug_term(term)}"],
                            kind="definition",
                            heading=term,
                            text=t,
                            source_url=d.source_url,
                            headings=list(headings),
                        )
                    )
            elif tag in ("UnorderedList", "OrderedList"):
                for item in ch:
                    if local(item.tag) != "ListItem":
                        continue
                    lab = item.get("NumberOverride")
                    t = text_of(item)
                    if t:
                        texts.append((f"({lab}) " if lab else "") + t)
            else:
                t = text_of(ch)
                if t:
                    texts.append(t)

    @staticmethod
    def _is_definition_list(lst) -> bool:
        items = [i for i in lst if local(i.tag) == "ListItem"]
        if not items:
            return False
        with_term = sum(1 for i in items if i.find(f".//{NS}Term") is not None)
        return with_term >= max(2, len(items) // 2)


# -- cross references ----------------------------------------------------------------------

_CHAIN = r"(?:\(\s*[A-Za-z0-9]{1,5}\s*\))+"


def _chain_labels(chain: str) -> list[str]:
    return [f"({x})" for x in re.findall(r"\(\s*([A-Za-z0-9]{1,5})\s*\)", chain or "")]


def _expand_range(a: str, b: str) -> list[str]:
    """'(4)'..'(7)' -> (4),(5),(6),(7); '(a)'..'(d)' likewise; otherwise just the endpoints."""
    x, y = a.strip("()"), b.strip("()")
    if x.isdigit() and y.isdigit() and 0 < int(y) - int(x) < 40:
        return [f"({i})" for i in range(int(x), int(y) + 1)]
    if re.fullmatch(r"[a-z]", x) and re.fullmatch(r"[a-z]", y) and x < y:
        return [f"({chr(c)})" for c in range(ord(x), ord(y) + 1)]
    return [a, b]


class UkResolver(Resolver):
    def __init__(self, doc_root: str, known=()):
        super().__init__(known)
        self.doc_root = doc_root
        self.act = PARENT_ACT.get(doc_root)

    def _p1(self, draft: Draft) -> str:
        """Id of the article/section/schedule paragraph containing ``draft``."""
        m = re.match(r"^(legislation-uk:[^()\[]+)", draft.id)
        return m.group(1) if m else draft.id

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        taken: list[tuple[int, int]] = []

        def add(s, e, ids):
            if any(s < te and ts < e for ts, te in taken):
                return
            taken.append((s, e))
            hits.append(RefHit(s, e, tuple(dict.fromkeys(ids))))

        p1 = self._p1(draft)
        root = self.doc_root
        # 1. "paragraph 3 of Schedule 1", "paragraphs 2 and 3 of Schedule 5"
        for m in re.finditer(
            r"\bparagraphs?\s+(?P<nums>\d+[A-Z]*(?:"
            + _CHAIN
            + r")?(?:\s*(?:,|and|or|to)\s*\d+[A-Z]*(?:"
            + _CHAIN
            + r")?)*)\s+of\s+Schedule\s+(?P<s>\d+[A-Z]*)",
            text,
            re.I,
        ):
            ids = []
            for n in re.finditer(r"(\d+[A-Z]*)(" + _CHAIN + r")?", m.group("nums")):
                ids.append(
                    f"legislation-uk:{root}/schedule/{m.group('s')}/paragraph/{n.group(1)}"
                    + "".join(_chain_labels(n.group(2)))
                )
            add(m.start(), m.end(), ids)
        # 2. articles / sections (with optional chains, lists and ranges)
        for m in re.finditer(
            r"\b(?P<kw>articles?|sections?|regulations?|rules?)\s+(?P<first>\d+[A-Z]*(?:"
            + _CHAIN
            + r")?)"
            r"(?P<more>(?:\s*(?:,|and|or|to)\s*\d+[A-Z]*(?:" + _CHAIN + r")?)*)"
            r"(?P<of>\s+of\s+(?:the\s+(?P<act>Act|[A-Z][\w\s()]*?Order\s+\d{4}|[A-Z][\w\s()]*?Act\s+\d{4})))?",
            text,
            re.I,
        ):
            kw = m.group("kw").lower().rstrip("s")
            if kw == "rule":
                continue
            target = root
            if m.group("of") and m.group("act"):
                if m.group("act").lower() == "act" and self.act:
                    target = self.act
                elif m.group("act").lower() != "act":
                    continue  # another named instrument we cannot map
            elif kw == "section" and self.act:
                target = self.act  # bare "section 21" in an SI means the parent Act
            elif kw == "section" and not root.startswith("ukpga"):
                continue
            if kw == "section" and "/section/" in target:
                target = target.split("/section/", 1)[0]
            unit = (
                "article"
                if kw == "article"
                else ("regulation" if kw == "regulation" else "section")
            )
            if target.startswith("ukpga") and unit != "section":
                continue
            items = [(None, m.group("first"))] + [
                (x.group(1), x.group(2))
                for x in re.finditer(
                    r"\s*(,|and|or|to)\s*(\d+[A-Z]*(?:" + _CHAIN + r")?)", m.group("more") or ""
                )
            ]
            ids: list[str] = []
            prev_num = None
            for conn, item in items:
                n = re.match(r"\d+[A-Z]*", item).group(0)
                chain = "".join(_chain_labels(item[len(n) :]))
                if conn == "to" and prev_num and prev_num.isdigit() and n.isdigit():
                    for k in range(int(prev_num) + 1, int(n)):
                        ids.append(f"legislation-uk:{target}/{unit}/{k}")
                ids.append(f"legislation-uk:{target}/{unit}/{n}{chain}")
                prev_num = n
            add(m.start(), m.end(), ids)
        # 3. "Schedule 5", "Part 1 of Schedule 5"
        for m in re.finditer(
            r"\b(?:Part\s+(?P<part>[0-9IVX]+)\s+of\s+)?Schedule\s+(?P<s>\d+[A-Z]*)\b", text
        ):
            sid = f"legislation-uk:{root}/schedule/{m.group('s')}"
            if m.group("part"):
                sid += f"/part/{m.group('part')}"
            add(m.start(), m.end(), [sid])
        # 4. relative "paragraph(s) (4) and (7)", "sub-paragraph (a)", "subsection (1)"
        for m in re.finditer(
            r"\b(?P<kw>sub-paragraphs?|subparagraphs?|paragraphs?|subsections?)\s+(?P<first>"
            + _CHAIN
            + r")"
            r"(?P<more>(?:\s*(?:,|and|or|to)\s*"
            + _CHAIN
            + r")*)(?:\s+of\s+(?P<of>this\s+article|this\s+section|"
            r"article\s+\d+[A-Z]*|section\s+\d+[A-Z]*))?",
            text,
            re.I,
        ):
            kw = m.group("kw").lower()
            base = p1
            of = (m.group("of") or "").lower()
            if of.startswith("article"):
                base = f"legislation-uk:{root}/article/{of.split()[1]}"
            elif of.startswith("section"):
                tgt = (
                    self.act
                    if (self.act and not root.startswith("ukpga"))
                    else root.split("/section/")[0]
                )
                base = f"legislation-uk:{tgt}/section/{of.split()[1]}"
            first = _chain_labels(m.group("first"))
            if kw.startswith("sub-") or kw.startswith("subp"):
                # sub-paragraph (a) -> inside the current paragraph,
                # unless the chain starts with a number
                cur = draft.id[len(p1) :]
                cur_para = re.match(r"^(\(\d+[A-Z]*\))", cur)
                if not (first and first[0].strip("()").isdigit()) and cur_para and base == p1:
                    base = p1 + cur_para.group(1)
            parts = [(None, first)] + [
                (x.group(1), _chain_labels(x.group(2)))
                for x in re.finditer(r"\s*(,|and|or|to)\s*(" + _CHAIN + r")", m.group("more") or "")
            ]
            ids: list[str] = []
            prev: list[str] | None = None
            for conn, labs in parts:
                if prev and len(labs) < len(prev):
                    labs = prev[: len(prev) - len(labs)] + labs
                if conn == "to" and prev and len(prev) == len(labs):
                    for mid in _expand_range(prev[-1], labs[-1])[1:-1]:
                        ids.append(base + "".join(labs[:-1]) + mid)
                ids.append(base + "".join(labs))
                prev = labs
            add(m.start(), m.end(), ids)
        # 5. bare "paragraph 26" inside a schedule, or right after "Schedule 2 (except ..."
        for m in re.finditer(r"\bparagraphs?\s+(?P<n>\d+[A-Z]*)\b(?!\s*\()", text):
            sched = re.search(r"/schedule/(\d+[A-Z]*)/", draft.id + "/")
            near = list(
                re.finditer(r"\bSchedule\s+(\d+[A-Z]*)\b", text[max(0, m.start() - 60) : m.start()])
            )
            s_no = near[-1].group(1) if near else (sched.group(1) if sched else None)
            if s_no:
                add(
                    m.start(),
                    m.end(),
                    [f"legislation-uk:{root}/schedule/{s_no}/paragraph/{m.group('n')}"],
                )
        hits.sort(key=lambda h: h.start)
        return hits


# -- entry points --------------------------------------------------------------------------


def _as_of_from(tree) -> str:
    for el in tree.iter("{http://purl.org/dc/terms/}valid"):
        if el.text:
            return el.text.strip()
    for attr in ("RestrictStartDate",):
        if tree.get(attr):
            return tree.get(attr)
    return date.today().isoformat()


def parse_xml(
    xml: bytes, doc: str, retrieved_at: str, source_url: str = ""
) -> tuple[list[dict], DocMeta]:
    tree = etree.fromstring(xml, etree.XMLParser(huge_tree=True, recover=True))
    doc_root = _doc_path_from_uri(tree.get("DocumentURI") or "") or "/".join(doc.split("/")[:3])
    as_of = _as_of_from(tree)
    b = _Builder(doc_root, as_of)
    for body in tree:
        if local(body.tag) in ("Primary", "Secondary", "EURetained"):
            b.walk(body, [])
    if not b.drafts:
        raise LookupError(f"no provisions found in {doc}")
    meta = DocMeta(
        source="legislation-uk",
        doc=doc,
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
        attribution=ATTRIBUTION,
        notes=[f"content from {source_url}"] if source_url else [],
    )
    return finalize(b.drafts, meta, UkResolver(doc_root)), meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    doc = doc.strip().strip("/")
    m = re.fullmatch(r"(?P<root>[a-z]+/\d{4}/\d+)(?P<rest>/.*)?", doc)
    if not m:
        raise ValueError(f"expected a legislation.gov.uk path like 'uksi/2005/1529', got {doc!r}")
    root, rest = m.group("root"), m.group("rest") or ""
    url = (
        f"{BASE}/{root}{rest}/data.xml"
        if as_of is None
        else f"{BASE}/{root}{rest}/{as_of.isoformat()}/data.xml"
    )
    resp = fetcher.get(url, accept="application/xml")
    return parse_xml(resp.content, doc, resp.retrieved_at, url)
