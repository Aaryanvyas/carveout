"""EUR-Lex connector via the Publications Office Cellar (EU law; reuse with attribution).

``eur-lex.europa.eu`` answers automated clients with HTTP 202 and a JavaScript bot challenge, so we
do not use it. The same documents are served by the Cellar content-negotiation endpoint
(``http://publications.europa.eu/resource/celex/<CELEX>`` with ``Accept: application/xhtml+xml``
and ``Accept-Language: eng``) and the Cellar SPARQL endpoint lists consolidated versions
(``0<CELEX[1:]>-YYYYMMDD``). Articles come from the latest consolidated version on or before
``as_of`` (consolidations omit the preamble); recitals come from the Official Journal original.

Annexes come from the same document as the articles. Their numbered points ("1.", "2.") become
``(1)``, ``(2)``. If Cellar lists a consolidated version but does not serve it (HTTP 404 in
English), and it serves no other consolidation either, the articles come from the Official Journal
original and the notes say so; if it serves only an older consolidation, ingestion stops (a source
to check by hand) rather than pin text that may miss amendments.

Ids: ``eurlex:32023R1114:art7(1)``, ``eurlex:32023R1114:art2(4)(a)``, ``eurlex:32023R1114:rec12``,
``eurlex:32024R1689:anxIII(5)(b)``.
Reuse: Commission Decision 2011/833/EU; "© European Union, https://eur-lex.europa.eu/".
"""

from __future__ import annotations

import json
import re
from datetime import date
from urllib.parse import urlencode

from lxml import html as lhtml

from ..core import DocMeta, Draft, Resolver, finalize
from ..http import FetchBlocked, FetchError
from ..markers import RefHit

LICENCE = "EUR-Lex-reuse"
ATTRIBUTION = (
    "© European Union, https://eur-lex.europa.eu/ (reuse under Commission Decision 2011/833/EU)"
)
CELLAR = "http://publications.europa.eu/resource/celex/{celex}"
SPARQL = "https://publications.europa.eu/webapi/rdf/sparql"
EURLEX_URL = "https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:{celex}"
HEADERS = {"Accept-Language": "eng"}
XHTML = "application/xhtml+xml"


def _classes(el) -> set[str]:
    return set((el.get("class") or "").split())


def _clean_text(el) -> str:
    """Text without footnote call-outs ("(1)" superscript links)."""
    parts: list[str] = []

    def walk(e):
        tag = e.tag if isinstance(e.tag, str) else ""
        skip = (
            tag == "a"
            and (e.get("href") or "").startswith("#")
            and re.fullmatch(r"\s*\(?\s*\*?\d*\s*\)?\s*", e.text_content() or "")
        )
        cls = _classes(e) if tag else set()
        if skip or "oj-note-tag" in cls or "modref" in cls or "arrow" in cls:
            if e.tail:
                parts.append(e.tail)
            return
        if e.text:
            parts.append(e.text)
        for ch in e:
            walk(ch)
        if e.tail and e is not el:
            parts.append(e.tail)

    walk(el)
    return " ".join("".join(parts).split())


_LABEL = re.compile(r"^\s*(\((?:[a-z]{1,3}|[0-9]{1,3}[a-z]?|[ivxlc]+)\)|—|–|-)\s*$")
_PARA_NUM = re.compile(r"^\s*(\d{1,3}[a-z]?)\.\s+")
_ANNEX_NUM = re.compile(r"^\s*(\d{1,3})\.\s*$")  # "1." heads a numbered point of an annex


def _is_label(label: str, annex: bool) -> bool:
    return bool(_LABEL.match(label) or (annex and _ANNEX_NUM.match(label)))


class _Article:
    def __init__(
        self,
        celex: str,
        art_no: str,
        heading: str,
        headings: list[str],
        url: str,
        kind: str,
        annex: bool = False,
    ):
        self.celex = celex
        self.annex = annex
        unit = f"anx{art_no}" if annex else f"art{art_no}"
        self.base = f"eurlex:{celex}:{unit}"
        self.url = url
        self.kind = kind
        self.heading = heading
        self.headings = [heading, *headings] if heading else list(headings)
        self.drafts: list[Draft] = []
        self.root = self.new(self.base, [unit])

    def new(self, pid: str, path: list[str]) -> Draft:
        ids = {d.id for d in self.drafts}
        base, n = pid, 1
        while pid in ids:
            n += 1
            pid = f"{base}[{n}]"
        d = Draft(
            id=pid,
            path=path,
            kind=self.kind,
            heading=self.heading,
            text="",
            source_url=self.url,
            headings=list(self.headings),
        )
        self.drafts.append(d)
        return d

    def child(self, parent: Draft, label: str) -> Draft:
        m = _ANNEX_NUM.match(label) if self.annex else None
        if m:
            label = f"({m.group(1)})"
        if label in ("—", "–", "-"):
            n = sum(1 for d in self.drafts if d.id.startswith(parent.id + "(indent-")) + 1
            label = f"(indent-{n})"
        return self.new(parent.id + label, [*parent.path, label])


def _append(d: Draft, t: str) -> None:
    if t:
        d.text = (d.text + " " + t).strip()


# -- consolidated (fmx2xhtml) layout ------------------------------------------------------


def _has_structure(el) -> bool:
    for e in el.iter():
        if not isinstance(e.tag, str):
            continue
        c = _classes(e)
        if "grid-container" in c or "no-parag" in c:
            return True
    return False


def _cons_content(el, d: Draft, art: _Article) -> None:
    base = owner = d  # later subparagraphs of a numbered paragraph are siblings of its <div>
    for ch in el:
        if not isinstance(ch.tag, str):
            continue
        c = _classes(ch)
        d = owner
        if "eli-title" in c or "title-article-norm" in c:
            continue
        if art.annex and any(k.startswith("title-annex") for k in c):
            continue
        if (
            ch.tag == "div"
            and "norm" in c
            and any(isinstance(x.tag, str) and "no-parag" in _classes(x) for x in ch)
        ):
            num_el = next(x for x in ch if isinstance(x.tag, str) and "no-parag" in _classes(x))
            num = re.sub(r"[.\s]+$", "", num_el.text_content().strip())
            p = art.child(base, f"({num})")
            owner = p
            rest = [x for x in ch if x is not num_el]
            for x in rest:
                if _has_structure(x):
                    _cons_content(x, p, art)
                else:
                    _append(p, _clean_text(x))
        elif "grid-container" in c:
            col1 = next(
                (x for x in ch if isinstance(x.tag, str) and "grid-list-column-1" in _classes(x)),
                None,
            )
            col2 = next(
                (x for x in ch if isinstance(x.tag, str) and "grid-list-column-2" in _classes(x)),
                None,
            )
            label = col1.text_content().strip() if col1 is not None else ""
            if _is_label(label, art.annex):
                p = art.child(d, label.strip())
                if col2 is not None:
                    if _has_structure(col2):
                        _cons_content(col2, p, art)
                    else:
                        _append(p, _clean_text(col2))
            else:
                _append(d, _clean_text(ch))
        elif _has_structure(ch):
            _cons_content(ch, d, art)
        else:
            _append(d, _clean_text(ch))


# -- Official Journal (convex) layout -----------------------------------------------------


def _oj_item(table, annex: bool = False):
    rows = table.xpath("./tbody/tr|./tr")
    if len(rows) != 1:
        return None
    tds = rows[0].xpath("./td")
    if len(tds) != 2:
        return None
    label = tds[0].text_content().strip()
    return (label, tds[1]) if _is_label(label, annex) else None


def _oj_content(el, d: Draft, art: _Article) -> None:
    for ch in el:
        if not isinstance(ch.tag, str):
            continue
        c = _classes(ch)
        if "oj-ti-art" in c or "eli-title" in c or (art.annex and "oj-doc-ti" in c):
            continue
        if ch.tag == "table":
            item = _oj_item(ch, art.annex)
            if item:
                p = art.child(d, item[0])
                _oj_content(item[1], p, art)
            else:
                _append(d, _clean_text(ch))
        elif ch.tag == "div" and re.fullmatch(r"\d{3}\.\d{3}", ch.get("id") or ""):
            first_p = next((x for x in ch if isinstance(x.tag, str) and x.tag == "p"), None)
            m = _PARA_NUM.match(first_p.text_content()) if first_p is not None else None
            if m:
                p = art.child(d, f"({m.group(1)})")
                for x in ch:
                    if x is first_p:
                        _append(p, _PARA_NUM.sub("", _clean_text(x), count=1))
                    elif x.tag == "table" and _oj_item(x, art.annex):
                        it = _oj_item(x, art.annex)
                        q = art.child(p, it[0])
                        _oj_content(it[1], q, art)
                    elif isinstance(x.tag, str):
                        _oj_content_or_text(x, p, art)
            else:
                _oj_content(ch, d, art)
        elif ch.tag == "div":
            _oj_content(ch, d, art)
        else:
            _append(d, _clean_text(ch))


def _oj_content_or_text(x, p: Draft, art: _Article) -> None:
    if x.xpath(".//table"):
        _oj_content(x, p, art)
    else:
        _append(p, _clean_text(x))


# -- document walk -------------------------------------------------------------------------


def parse_articles(doc_html: bytes, celex: str, url: str, consolidated: bool) -> list[Draft]:
    root = lhtml.fromstring(doc_html)
    drafts: list[Draft] = []
    for art_div in root.xpath('//div[starts-with(@id, "art_") and not(contains(@id, "."))]'):
        art_no = art_div.get("id")[4:]
        title_p = art_div.xpath(
            './/p[contains(@class, "sti-art") or contains(@class, "stitle-article")]'
        )
        heading = _clean_text(title_p[0]) if title_p else ""
        # enclosing Title / Chapter / Section headings
        hs: list[str] = []
        for anc in art_div.iterancestors():
            aid = anc.get("id") or ""
            if re.match(r"(tis|cpt|sct)_", aid):
                ps = anc.xpath(
                    './p[contains(@class,"title-division") or contains(@class,"oj-ti-section")]'
                    '|./div[contains(@class,"eli-title")]/p'
                )
                label = " ".join(_clean_text(p) for p in ps).strip()
                if label:
                    hs.append(label)
        kind = "definition" if re.search(r"\bdefinitions?\b", heading, re.I) else "rule"
        art = _Article(
            celex, art_no, heading, hs, f"{url}#art_{art_no}" if not consolidated else url, kind
        )
        (_cons_content if consolidated else _oj_content)(art_div, art.root, art)
        drafts.extend(art.drafts)
    return drafts


def parse_annexes(doc_html: bytes, celex: str, url: str, consolidated: bool) -> list[Draft]:
    """Annexes: ``eurlex:<CELEX>:anxIII``; numbered points ``anxIII(5)``; lettered ``(5)(b)``."""
    root = lhtml.fromstring(doc_html)
    drafts: list[Draft] = []
    for div in root.xpath('//div[starts-with(@id, "anx_")]'):
        no = re.sub(r"\s+", "", (div.get("id") or "")[4:].replace("\xa0", " "))
        if not re.fullmatch(r"[IVXLC]+[a-z]?|\d+[a-z]?", no):
            continue
        if any((a.get("id") or "").startswith("anx_") for a in div.iterancestors()):
            continue
        titles = div.xpath('.//p[contains(@class,"title-annex-2") or contains(@class,"oj-doc-ti")]')
        subtitle = [_clean_text(t) for t in titles if not re.match(r"^ANNEX\b", _clean_text(t))]
        heading = subtitle[0] if subtitle else f"Annex {no}"
        kind = "other" if re.search(r"correlation table", heading, re.I) else "rule"
        art = _Article(
            celex,
            no,
            heading,
            [],
            f"{url}#anx_{no}" if not consolidated else url,
            kind,
            annex=True,
        )
        (_cons_content if consolidated else _oj_content)(div, art.root, art)
        drafts.extend(art.drafts)
    return drafts


def parse_recitals(doc_html: bytes, celex: str, url: str, as_of: str) -> list[Draft]:
    root = lhtml.fromstring(doc_html)
    out: list[Draft] = []
    for div in root.xpath('//div[starts-with(@id, "rct_")]'):
        n = div.get("id")[4:]
        tds = div.xpath(".//td")
        text = _clean_text(tds[1]) if len(tds) >= 2 else _clean_text(div)
        out.append(
            Draft(
                id=f"eurlex:{celex}:rec{n}",
                path=[f"rec{n}"],
                kind="recital",
                heading=f"Recital {n}",
                text=text,
                source_url=url,
                headings=[],
                as_of=as_of,
            )
        )
    return out


# -- cross references ----------------------------------------------------------------------

_ACT = re.compile(
    r"\b(?P<kind>Regulation|Directive|Decision)\s+(?:\((?P<inst>EU|EC|EEC|Euratom)\)\s+)?(?P<no>No\s+)?"
    r"(?P<a>\d{1,4})/(?P<b>\d{1,4})(?:/(?P<suffix>EU|EC|EEC))?"
)


def act_celex(kind: str, a: str, b: str, no: bool) -> str | None:
    """'Regulation (EU) 2023/1114' -> 32023R1114; 'Regulation (EU) No 1093/2010' -> 32010R1093;
    'Directive 2014/65/EU' -> 32014L0065; 'Directive 93/22/EEC' -> 31993L0022."""
    letter = {"Regulation": "R", "Directive": "L", "Decision": "D"}[kind]
    year, num = (b, a) if no else (a, b)
    if len(year) == 2:
        year = "19" + year
    if len(year) != 4:
        return None
    return f"3{year}{letter}{int(num):04d}"


class EurlexResolver(Resolver):
    def __init__(self, celex: str, known=()):
        super().__init__(known)
        self.celex = celex

    def find(self, text: str, draft: Draft) -> list[RefHit]:
        hits: list[RefHit] = []
        taken: list[tuple[int, int]] = []
        me = f"eurlex:{self.celex}"
        m_art = re.match(r"eurlex:[^:]+:art(\d+[a-z]?)(\(\d+[a-z]?\))?", draft.id)
        cur_art = m_art.group(1) if m_art else None
        cur_par = m_art.group(2) if m_art and m_art.group(2) else ""

        def add(s, e, ids):
            if any(s < te and ts < e for ts, te in taken):
                return
            taken.append((s, e))
            hits.append(RefHit(s, e, tuple(dict.fromkeys(ids))))

        # "point (b) of Article 4(3)", "points (a) to (d) of Article 5(1)"
        point_pat = r"points?\s+(?P<pts>\([a-z0-9]+\)(?:\s*(?:,|and|or|to)\s*\([a-z0-9]+\))*)"
        art_pat = (
            r"Articles?\s+(?P<arts>\d+[a-z]?(?:\(\d+[a-z]?\))*(?:\s*(?:,|and|or|to)\s*\d+[a-z]?(?:\(\d+[a-z]?\))*)*)"
            r"(?:,\s*(?:first|second|third|fourth|fifth)\s+subparagraph)?(?:,\s*"
            + point_pat.replace("pts", "pts2")
            + r")?"
        )
        for m in re.finditer(
            r"(?:" + point_pat + r"\s+of\s+)?" + art_pat + r"(?P<of>\s+of\s+(?:this\s+Regulation|"
            r"(?:Regulation|Directive|Decision)\s+(?:\([A-Za-z]+\)\s+)?(?:No\s+)?\d{1,4}/\d{1,4}(?:/[A-Z]+)?))?",
            text,
        ):
            target = me
            of = m.group("of")
            if of and "this" not in of:
                am = _ACT.search(of)
                c = (
                    act_celex(am.group("kind"), am.group("a"), am.group("b"), bool(am.group("no")))
                    if am
                    else None
                )
                if not c:
                    continue
                target = f"eurlex:{c}"
            ids: list[str] = []
            items = re.findall(r"(,|and|or|to)?\s*(\d+[a-z]?)((?:\(\d+[a-z]?\))*)", m.group("arts"))
            prev = None
            for conn, num, chain in items:
                if conn == "to" and prev and prev.isdigit() and num.isdigit():
                    ids.extend(f"{target}:art{k}" for k in range(int(prev) + 1, int(num)))
                pts = m.group("pts") or m.group("pts2")
                if pts and len(items) == 1:
                    for p in re.findall(r"\(([a-z0-9]+)\)", pts):
                        ids.append(f"{target}:art{num}{chain}({p})")
                else:
                    ids.append(f"{target}:art{num}{chain}")
                prev = num
            add(m.start(), m.end(), ids)
        if cur_art:
            # "paragraph 1", "paragraphs 2 and 3", "paragraph 1, point (b)";
            # "point (a)" alone means a point of the same paragraph
            for m in re.finditer(
                r"\b[Pp]aragraphs?\s+(?P<ps>\d+[a-z]?(?:\s*(?:,|and|or|to)\s*\d+[a-z]?)*)"
                r"(?:,\s*(?:first|second|third)\s+subparagraph)?(?:,\s*" + point_pat + r")?"
                r"(?:\s+of\s+this\s+Article)?",
                text,
            ):
                nums = re.findall(r"\d+[a-z]?", m.group("ps"))
                ids = []
                if m.group("pts") and len(nums) == 1:
                    ids = [
                        f"{me}:art{cur_art}({nums[0]})({p})"
                        for p in re.findall(r"\(([a-z0-9]+)\)", m.group("pts"))
                    ]
                else:
                    if (
                        re.search(r"\bto\b", m.group("ps"))
                        and len(nums) == 2
                        and all(n.isdigit() for n in nums)
                    ):
                        nums = [str(k) for k in range(int(nums[0]), int(nums[1]) + 1)]
                    ids = [f"{me}:art{cur_art}({n})" for n in nums]
                add(m.start(), m.end(), ids)
            for m in re.finditer(
                r"\b"
                + point_pat
                + r"(?:\s+of\s+(?:the\s+)?(?:first|second|this)\s+(?:sub)?paragraph)?",
                text,
            ):
                labs = re.findall(r"\(([a-z0-9]+)\)", m.group("pts"))
                if (
                    re.search(r"\bto\b", m.group("pts"))
                    and len(labs) == 2
                    and all(len(x) == 1 and x.isalpha() for x in labs)
                ):
                    labs = [chr(c) for c in range(ord(labs[0]), ord(labs[1]) + 1)]
                add(m.start(), m.end(), [f"{me}:art{cur_art}{cur_par}({p})" for p in labs])
        # Titles / Chapters of this act, and other acts as a whole
        for m in re.finditer(r"\bTitle\s+(?P<t>[IVX]+[a-z]?)\b", text):
            add(m.start(), m.end(), [f"{me}:title{m.group('t')}"])
        for m in _ACT.finditer(text):
            c = act_celex(m.group("kind"), m.group("a"), m.group("b"), bool(m.group("no")))
            if c:
                add(m.start(), m.end(), [f"eurlex:{c}"])
        hits.sort(key=lambda h: h.start)
        return hits


# -- entry points --------------------------------------------------------------------------


def consolidated_versions(fetcher, celex: str) -> list[str]:
    q = (
        "PREFIX cdm: <http://publications.europa.eu/ontology/cdm#> SELECT DISTINCT ?celex WHERE { "
        '?w cdm:resource_legal_id_celex ?celex . FILTER(STRSTARTS(STR(?celex), "0'
        + celex[1:]
        + '-")) }'
    )
    resp = fetcher.get(
        SPARQL + "?" + urlencode({"query": q}), accept="application/sparql-results+json"
    )
    data = json.loads(resp.content)
    return sorted(b["celex"]["value"] for b in data["results"]["bindings"])


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    celex = doc.strip().upper().removeprefix("CELEX:")
    if not re.fullmatch(r"3\d{4}[RLD]\d{4}", celex):
        raise ValueError(f"expected a CELEX number like 32023R1114, got {doc!r}")
    oj = fetcher.get(CELLAR.format(celex=celex), accept=XHTML, headers=HEADERS)
    oj_date = _oj_date(oj.content) or "unknown"
    versions = consolidated_versions(fetcher, celex)
    if as_of is not None:
        versions = [v for v in versions if v.rsplit("-", 1)[1] <= as_of.strftime("%Y%m%d")]
    notes = [f"recitals from {oj.final_url}"]
    cons, cons_celex = None, None
    for i, v in enumerate(reversed(versions)):
        try:
            cons = fetcher.get(CELLAR.format(celex=v), accept=XHTML, headers=HEADERS)
        except FetchBlocked:
            raise
        except FetchError as exc:
            if "HTTP 404" not in str(exc):
                raise
            notes.append(f"consolidated {v} not served by Cellar (HTTP 404)")
            continue
        if i > 0:
            raise FetchBlocked(
                f"Cellar does not serve the latest consolidation of {celex} ({versions[-1]}), "
                f"only the older {v}: check by hand"
            )
        cons_celex = v
        break
    if cons is not None and cons_celex is not None:
        d = cons_celex.rsplit("-", 1)[1]
        art_as_of = f"{d[:4]}-{d[4:6]}-{d[6:]}"
        art_url = EURLEX_URL.format(celex=cons_celex)
        articles = parse_articles(cons.content, celex, art_url, consolidated=True)
        articles += parse_annexes(cons.content, celex, art_url, consolidated=True)
        retrieved = max(oj.retrieved_at, cons.retrieved_at)
        notes.append(f"articles and annexes from consolidated {cons_celex} ({cons.final_url})")
    else:
        art_as_of = oj_date
        oj_url = EURLEX_URL.format(celex=celex)
        articles = parse_articles(oj.content, celex, oj_url, consolidated=False)
        articles += parse_annexes(oj.content, celex, oj_url, consolidated=False)
        retrieved = oj.retrieved_at
        notes.append(
            "articles and annexes from the Official Journal original (no consolidation served)"
        )
    recitals = parse_recitals(oj.content, celex, EURLEX_URL.format(celex=celex), oj_date)
    meta = DocMeta(
        source="eurlex",
        doc=celex,
        as_of=art_as_of,
        retrieved_at=retrieved,
        licence=LICENCE,
        attribution=ATTRIBUTION,
        notes=notes,
    )
    return finalize(recitals + articles, meta, EurlexResolver(celex)), meta


def _oj_date(doc_html: bytes) -> str | None:
    root = lhtml.fromstring(doc_html)
    for p in root.xpath('//p[contains(@class,"oj-hd-date")]'):
        m = re.search(r"(\d{1,2})\.(\d{1,2})\.(\d{4})", p.text_content())
        if m:
            return f"{m.group(3)}-{int(m.group(2)):02d}-{int(m.group(1)):02d}"
    return None


def parse_files(
    oj_html: bytes,
    cons_html: bytes | None,
    celex: str,
    cons_date: str | None,
    retrieved_at: str = "1970-01-01T00:00:00Z",
) -> list[dict]:
    """Offline entry point for tests (saved Cellar XHTML)."""
    oj_date = _oj_date(oj_html) or "unknown"
    url = EURLEX_URL.format(celex=celex)
    if cons_html is not None:
        articles = parse_articles(cons_html, celex, url, consolidated=True)
        articles += parse_annexes(cons_html, celex, url, consolidated=True)
        as_of = cons_date or oj_date
    else:
        articles = parse_articles(oj_html, celex, url, consolidated=False)
        articles += parse_annexes(oj_html, celex, url, consolidated=False)
        as_of = oj_date
    recitals = parse_recitals(oj_html, celex, EURLEX_URL.format(celex=celex), oj_date)
    meta = DocMeta(
        source="eurlex", doc=celex, as_of=as_of, retrieved_at=retrieved_at, licence=LICENCE
    )
    return finalize(recitals + articles, meta, EurlexResolver(celex))
