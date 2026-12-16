"""Generate ``Lexcore/Corpus/<Source>/<Doc>.lean`` from ``corpus/MANIFEST.json``.

One Lean module per corpus document, one ``Provision`` definition per provision, so that a
formalisation can cite a pinned provision by name::

    Lexcore.Corpus.LegislationUK.Ukpga_2000_8_s21.s21_2_a
    -- legislation-uk:ukpga/2000/8/section/21(2)(a)

Names are derived from the provision's ``path`` within its document, deterministically: split
into alphanumeric tokens and joined by ``_``, with ``section`` written ``s`` and
``article`` written ``art`` (``s21_2_a``, ``art63_5_a``, ``rec1``); an eCFR section number gets an
``s`` prefix (``s230_144_e_1``). Two ids that would collide get a short hash suffix.

The output is a pure function of the corpus files and the manifest. CI regenerates it and fails if
the committed files differ (``lexcore gen-lean --check``).
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .corpus import Provision, read_jsonl
from .ingest.manifest import load_manifest

SOURCE_NAMESPACES = {
    "legislation-uk": "LegislationUK",
    "eurlex": "Eurlex",
    "ecfr": "Ecfr",
    "fca-handbook": "FcaHandbook",
    "uscode": "Uscode",
    "justice-ca": "JusticeCA",
    "legislation-au": "LegislationAU",
    "hkel": "Hkel",
    "egov": "Egov",
}
ABBREV = {"section": "s", "article": "art", "regulation": "reg", "schedule": "sch"}
_TOKEN = re.compile(r"[A-Za-z0-9]+")
_LEAN_KEYWORDS = {"at", "by", "do", "else", "end", "fun", "if", "in", "let", "then", "with"}


def _camel(s: str) -> str:
    return "".join(t[:1].upper() + t[1:] for t in _TOKEN.findall(s))


def source_namespace(source: str) -> str:
    return SOURCE_NAMESPACES.get(source) or _camel(source)


# e-Gov law ids with a short Lean name
EGOV_LAWS = {"323AC0000000025": "Fiea"}


def doc_name(source: str, doc: str) -> str:
    """Lean module/namespace component for a document."""
    toks = _TOKEN.findall(doc)
    if source == "ecfr" and len(toks) >= 2 and toks[1].upper() == "CFR":
        # "17 CFR 230.144" -> CFR17_230_144
        name = "CFR" + toks[0] + "_" + "_".join(toks[2:])
    elif source == "uscode" and len(toks) >= 2 and toks[1].upper() == "USC":
        # "15 USC 77e" -> USC15_77e
        name = "USC" + toks[0] + "_" + "_".join(toks[2:])
    elif source == "justice-ca" and doc.count("/") == 4:
        # "eng/acts/B-1.01/section/413" -> B_1_01_s413_en; "fra/lois/..." -> ..._art413_fr
        lang_dir, _, code, unit, num = doc.split("/")
        name = "_".join(
            [*_TOKEN.findall(code), ABBREV.get(unit, unit) + "_".join(_TOKEN.findall(num))]
        ) + ("_en" if lang_dir == "eng" else "_fr")
    elif source == "legislation-au" and len(toks) == 3 and toks[1] == "section":
        # "C2004A00818/section/911A" -> C2004A00818_s911A
        name = f"{toks[0]}_s{toks[2]}"
    elif source == "hkel" and doc.count("/") == 3:
        # "en/cap571/section/114" -> Cap571_s114_en; "zh-Hant/..." -> Cap571_s114_zh
        lang, cap, _, num = doc.split("/")
        name = f"{cap.capitalize()}_s{num}_{'en' if lang == 'en' else 'zh'}"
    elif source == "egov" and doc.count("/") == 2:
        # "323AC0000000025/article/33_2" -> Fiea_art33_2 (known laws), else Law<id>_art33_2
        law_id, _, num = doc.split("/")
        name = f"{EGOV_LAWS.get(law_id, 'Law' + law_id)}_art{num}"
    elif source == "eurlex" and len(toks) == 1 and toks[0][:1].isdigit():
        name = "Celex" + toks[0]
    else:
        out: list[str] = []
        for t in toks:
            if out and out[-1] in ABBREV.values() and t.isdigit():
                out[-1] += t
            else:
                out.append(ABBREV.get(t.lower(), t))
        name = "_".join(out)
    name = name[:1].upper() + name[1:]
    return name if name[:1].isalpha() else "D" + name


def local_name(p: Provision) -> str:
    """Lean definition name of a provision within its document namespace."""
    toks = _TOKEN.findall("-".join(p.path)) or ["root"]
    out: list[str] = []
    for t in toks:
        t2 = ABBREV.get(t.lower(), t)
        if out and out[-1] in ABBREV.values() and t.isdigit():
            out[-1] += t
        else:
            out.append(t2)
    name = "_".join(out)
    if p.source in ("ecfr", "uscode") and name[:1].isdigit():
        name = "s" + name
    if not name[:1].isalpha():
        name = "p" + name
    if name in _LEAN_KEYWORDS:
        name += "_"
    return name


def lean_str(s: str) -> str:
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


def doc_comment(s: str) -> str:
    # Lean block comments nest: neutralise the delimiters (display only; the hash is authority).
    return s.replace("/-", "/ -").replace("-/", "- /")


def module_path(source: str, doc: str) -> tuple[str, str]:
    """(module name, relative file path) of a document's generated module."""
    ns = source_namespace(source)
    dn = doc_name(source, doc)
    return f"Lexcore.Corpus.{ns}.{dn}", f"Lexcore/Corpus/{ns}/{dn}.lean"


def names_for(provs: list[Provision]) -> dict[str, str]:
    """Provision id -> Lean name, unique within the document."""
    names: dict[str, str] = {}
    used: dict[str, str] = {}
    for p in provs:
        n = local_name(p)
        if n in used:
            n = f"{n}_{hashlib.sha256(p.id.encode()).hexdigest()[:6]}"
        used[n] = p.id
        names[p.id] = n
    return names


def emit_doc(entry: dict, provs: list[Provision]) -> str:
    mod, _ = module_path(entry["source"], entry["doc"])
    names = names_for(provs)
    lang = entry.get("lang", "en")
    authoritative = entry.get("authoritative", True)
    w: list[str] = [
        "import Lexcore.Provision",
        "",
        "/-!",
        f"# {doc_comment(entry['source'])}: {doc_comment(entry['doc'])}",
        "",
        "GENERATED by `lexcore gen-lean` from `corpus/MANIFEST.json`. Do not edit.",
        "",
        f"* corpus file: `corpus/{entry['path']}`",
        f"* as of (version at source): {entry.get('as_of')}",
        f"* licence: {entry.get('licence')}; text redistributed: {entry.get('store_text')}",
        f"* attribution: {doc_comment(entry.get('attribution') or '')}",
        f"* language: {lang}; authoritative: {str(authoritative).lower()}",
        f"* provisions: {len(provs)}; content digest `{entry.get('content_digest')}`",
        "",
        "Docstrings repeat each provision's verbatim text for reading; the corpus file is the",
        "authority and `sha256` is its hash.",
        "-/",
        "",
        f"namespace {mod}",
        "",
        "open Lexcore",
        "",
    ]
    for p in provs:
        heading = f" — {p.heading}" if p.heading else ""
        body = p.text if p.store_text else "(text not redistributed: see the source URL)"
        w.append(f"/-- `{doc_comment(p.id)}`{doc_comment(heading)}")
        w.append("")
        w.append(doc_comment(body) if body else "(no text of its own: a heading or container)")
        w.append("-/")
        w.append(f"def {names[p.id]} : Provision where")
        w.append(f"  id := {lean_str(p.id)}")
        w.append(f"  source := {lean_str(p.source)}")
        w.append(f"  doc := {lean_str(p.doc)}")
        w.append(f"  asOf := {lean_str(p.as_of or '')}")
        w.append(f"  sha256 := {lean_str(p.sha256)}")
        w.append(f"  url := {lean_str(p.source_url or '')}")
        w.append(f"  kind := {lean_str(p.kind)}")
        if lang != "en":
            w.append(f"  lang := {lean_str(lang)}")
        if not authoritative:
            w.append("  authoritative := false")
        w.append("")
    w.append("/-- Every provision of this document, in document order. -/")
    w.append("def all : List Provision := [")
    w.extend(f"  {names[p.id]}," for p in provs[:-1])
    if provs:
        w.append(f"  {names[provs[-1].id]}")
    w.append("]")
    w.append("")
    w.append(f"end {mod}")
    return "\n".join(w) + "\n"


def generate(root: Path, corpus: Path | None = None) -> dict[str, str]:
    """Relative path -> content of every generated file (``Lexcore/Corpus.lean`` included)."""
    corpus = corpus or root / "corpus"
    manifest = load_manifest(corpus)
    files: dict[str, str] = {}
    mods: list[tuple[str, str, str]] = []
    for entry in manifest["docs"]:
        provs = read_jsonl(corpus / entry["path"])
        mod, rel = module_path(entry["source"], entry["doc"])
        files[rel] = emit_doc(entry, provs)
        mods.append((mod, entry["source"], entry["doc"]))
    idx = [f"import {m}" for m, _, _ in mods]
    idx += [
        "",
        "/-!",
        "# The pinned corpus as Lean data",
        "",
        "GENERATED by `lexcore gen-lean` from `corpus/MANIFEST.json`. Do not edit.",
        "One module per corpus document; see `Lexcore/Provision.lean`.",
        "-/",
        "",
    ]
    idx += [
        "namespace Lexcore.Corpus",
        "",
        "open Lexcore",
        "",
        "/-- Every pinned provision, document by document (manifest order). -/",
        "def all : List Provision :=",
    ]
    idx += [f"  {m}.all ++" for m, _, _ in mods]
    idx += ["  []", "", "end Lexcore.Corpus"]
    files["Lexcore/Corpus.lean"] = "\n".join(idx) + "\n"
    return files


def stale_files(root: Path) -> list[str]:
    """Generated files that are missing, differ, or should not exist."""
    files = generate(root)
    out = [rel for rel, txt in files.items() if _read(root / rel) != txt]
    gen_dir = root / "Lexcore" / "Corpus"
    if gen_dir.is_dir():
        for f in sorted(gen_dir.rglob("*.lean")):
            rel = f.relative_to(root).as_posix()
            if rel not in files:
                out.append(rel)
    return sorted(out)


def write(root: Path) -> list[str]:
    files = generate(root)
    changed = []
    for rel, txt in files.items():
        p = root / rel
        if _read(p) != txt:
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(txt, encoding="utf-8")
            changed.append(rel)
    gen_dir = root / "Lexcore" / "Corpus"
    for f in sorted(gen_dir.rglob("*.lean")):
        rel = f.relative_to(root).as_posix()
        if rel not in files:
            f.unlink()
            changed.append(rel)
    return changed


def _read(p: Path) -> str | None:
    return p.read_text(encoding="utf-8") if p.is_file() else None
