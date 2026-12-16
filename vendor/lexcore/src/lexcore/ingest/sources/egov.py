"""e-Gov law API v2 connector (Japanese laws and regulations; PDL1.0).

Findings (2026-12-16):

* e-Gov 法令検索 (laws.e-gov.go.jp, Digital Agency) serves every Act, Cabinet Order and
  ministerial ordinance through a keyless JSON API: ``/api/2/law_data/<law id>`` with
  ``law_full_text_format=json`` returns the text as an element tree (``{"tag", "attr",
  "children"}``), ``elm=MainProvision-Article_29`` narrows it to one article and ``asof=`` picks the
  version in force on a date. ``revision_info.amendment_enforcement_date`` is the date the
  returned version took effect. robots.txt is the site's HTML shell (no rules).
* Statutes, Cabinet Orders and ministerial ordinances are excluded from copyright (Copyright Act,
  Art. 13). The site's terms (https://laws.e-gov.go.jp/terms/, a JavaScript page; its text is in
  the page's script bundle) put its content under the Public Data License 1.0 (公共データ利用規約
  （第1.0版）, PDL1.0), which allows anyone to "複製、公衆送信、翻訳・変形等の翻案等、自由に利用
  できます ... 商用利用も可能です" on condition of a source statement, and is compatible with
  CC BY 4.0. The e-Gov terms ask for "出典：..." with the page; the attribution says so.
* Only the Japanese text has legal effect; Japanese Law Translation (MOJ) English versions are not
  authoritative and are not ingested here. If e-Gov differs from the Official Gazette (官報), the
  Gazette prevails.

Docs are ``<law id>/article/<number>`` with e-Gov's article numbers (``29``, ``33_2``); ids use the
English citation form: ``egov:323AC0000000025/article/33-2(1)(i)`` is Article 33-2, paragraph
(1), item (i). Items (号, 一 二 ...) are written as lower-case roman numerals and subitems (イ ロ ハ
...) as letters, as Japanese Law Translation does. The text of a paragraph or item is its
sentences joined as printed; columns (as in definition tables) are joined with a space. Article
captions are headings. The carve-out marker detector reads English only, so Japanese provisions
carry no markers and no resolved references: a formalisation accounts for their carve-outs in
observations.
"""

from __future__ import annotations

import json
import re
from datetime import date

from ..core import DocMeta, Draft, finalize

LICENCE = "PDL-1.0"
API = "https://laws.e-gov.go.jp/api/2/law_data"
SITE = "https://laws.e-gov.go.jp/law"
ATTRIBUTION = (
    "出典：e-Gov法令検索（https://laws.e-gov.go.jp/）、PDL1.0 "
    "（https://www.digital.go.jp/resources/open_data/public_data_license_v1.0）. Source: e-Gov "
    "Law Search (Digital Agency), Public Data License 1.0. Statutes are not protected by "
    "copyright (Copyright Act, Art. 13). The words are unchanged; the corpus splits each article "
    "into provisions."
)

_ROMAN = (
    (1000, "m"), (900, "cm"), (500, "d"), (400, "cd"), (100, "c"), (90, "xc"),
    (50, "l"), (40, "xl"), (10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i"),
)  # fmt: skip
_LEVELS = ("Item", "Subitem1", "Subitem2", "Subitem3")
_SENTENCES = {
    "ParagraphSentence", "ItemSentence", "Subitem1Sentence", "Subitem2Sentence", "Subitem3Sentence",
}  # fmt: skip


def parse_doc(doc: str) -> tuple[str, str]:
    """``323AC0000000025/article/29`` -> (law id, e-Gov article number)."""
    m = re.fullmatch(r"\s*([0-9]{3}[A-Z]{2}[0-9A-Z]{10})/article/([0-9]+(?:_[0-9]+)*)\s*", doc)
    if not m:
        raise ValueError(f"expected a doc like '323AC0000000025/article/29', got {doc!r}")
    return m.group(1), m.group(2)


def roman(n: int) -> str:
    out = ""
    for v, s in _ROMAN:
        while n >= v:
            out, n = out + s, n - v
    return out


def _label(tag: str, num: str) -> str:
    """e-Gov ``Num`` attribute -> id label: paragraph ``(2)``, item ``(iii)``, subitem ``(a)``;
    branch numbers (``2_2``) become ``-2``."""
    head, *branch = num.split("_")
    n = int(head)
    if tag == "Paragraph":
        core = str(n)
    elif tag == "Item":
        core = roman(n)
    else:
        core = chr(ord("a") + n - 1) if n <= 26 else f"z{n}"
    return "(" + core + "".join(f"-{b}" for b in branch) + ")"


def _text(node) -> str:
    if isinstance(node, str):
        return node
    if node["tag"] in ("Rt",):  # ruby readings are not part of the text
        return ""
    if node["tag"] == "Column":
        return " " + "".join(_text(c) for c in node["children"]) + " "
    return "".join(_text(c) for c in node["children"])


def _own_text(node) -> str:
    return "".join(
        _text(c) for c in node["children"] if not isinstance(c, str) and c["tag"] in _SENTENCES
    )


def segment_article(art: dict, prefix: str, url: str) -> list[Draft]:
    """One draft per paragraph, item and subitem of an e-Gov ``Article`` node."""
    caption = "".join(
        _text(c) for c in art["children"] if not isinstance(c, str) and c["tag"] == "ArticleCaption"
    ).strip()
    unit = f"article/{art['attr']['Num'].replace('_', '-')}"
    out = [Draft(prefix, [unit], "rule", caption, "", url, [caption] if caption else [])]

    def walk(node, path: list[str]) -> None:
        for c in node["children"]:
            if isinstance(c, str) or c["tag"] not in ("Paragraph", *_LEVELS):
                continue
            p = [*path, _label(c["tag"], c["attr"]["Num"])]
            out.append(
                Draft(
                    prefix + "".join(p[1:]), p, "rule", "", _own_text(c), url, list(out[0].headings)
                )
            )
            walk(c, p)

    walk(art, [unit])
    return out


def parse_law_json(data: dict, doc: str, retrieved_at: str = "1970-01-01T00:00:00Z"):
    """Parse an ``/api/2/law_data`` JSON answer narrowed to one article (offline entry point)."""
    law_id, num = parse_doc(doc)
    rev = data.get("revision_info") or {}
    if rev.get("repeal_status") not in (None, "None"):
        raise LookupError(f"{doc}: law is repealed ({rev.get('repeal_status')})")
    art = data.get("law_full_text")
    if not isinstance(art, dict) or art.get("tag") != "Article" or art["attr"].get("Num") != num:
        raise LookupError(f"{doc}: the answer is not Article {num}")
    as_of = rev.get("amendment_enforcement_date") or (data.get("law_info") or {}).get(
        "promulgation_date"
    )
    url = f"{SITE}/{law_id}#Mp-At_{num}"
    norm = f"{law_id}/article/{num}"
    meta = DocMeta(
        source="egov",
        doc=norm,
        as_of=as_of,
        retrieved_at=retrieved_at,
        licence=LICENCE,
        attribution=ATTRIBUTION,
        notes=[f"revision {rev.get('law_revision_id')}: {rev.get('law_title')}"],
    )
    prefix = f"egov:{law_id}/article/{num.replace('_', '-')}"
    provs = finalize(segment_article(art, prefix, url), meta)
    for p in provs:
        p["lang"] = "ja"
    return provs, meta


def ingest(doc: str, *, as_of: date | None = None, fetcher) -> tuple[list[dict], DocMeta]:
    """The version in force on ``as_of`` (default: the current one)."""
    law_id, num = parse_doc(doc)
    url = f"{API}/{law_id}?law_full_text_format=json&elm=MainProvision-Article_{num}"
    if as_of is not None:
        url += f"&asof={as_of.isoformat()}"
    resp = fetcher.get(url, accept="application/json")
    return parse_law_json(json.loads(resp.content), doc, resp.retrieved_at)
