"""Marker migration: what the current detector would change in the committed corpus, without
rewriting it.

The detector needs more than a provision's text: its ancestor headings (e.g. FPO "PART IV EXEMPT
COMMUNICATIONS") and the cross-references the source resolver found, with their spans. Neither is
stored in the corpus, so ``capture`` re-ingests every corpus document (same ``as_of``) through the
real connectors and saves that *detector context* per provision, keyed by id and sha256, to
``tests/ingest/fixtures/detector_context.jsonl``. ``reannotate`` then re-runs the detector in memory
over the committed text with the saved context, offline. A provision whose text changed upstream
(sha256 mismatch) falls back to its own heading and no refs; ``migration`` reports how many.

``migration`` compares the in-memory result with the committed markers per document (added /
removed / unchanged by marker id) and, for every provision cited by a pack (rule ``cites`` and
exception ``cites``), lists the markers pack authors must newly handle and those that would vanish.

    python -m carveout.ingest.migrate capture  [--corpus corpus] [--cache-dir DIR]
    python -m carveout.ingest.migrate report   [--corpus corpus] [--packs packs] [--out PATH]
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from collections import Counter
from datetime import date
from pathlib import Path

from .core import annotate, capture_context, ingest, read_corpus
from .markers import RefHit

FIXTURES = Path("tests/ingest/fixtures")
DEFAULT_CONTEXT = FIXTURES / "detector_context.jsonl"
DEFAULT_OUT = FIXTURES / "marker_migration.json"


# -- detector context ------------------------------------------------------------------------


def capture(corpus: Path, out: Path, fetcher=None, docs: list[str] | None = None) -> dict:
    """Re-ingest each corpus document and save the detector context of every provision."""
    manifest = json.loads((corpus / "MANIFEST.json").read_text(encoding="utf-8"))
    existing = load_context(out) if out.exists() else {}
    stats = {}
    for entry in manifest["docs"]:
        if docs and entry["doc"] not in docs:
            continue
        committed = {p["id"]: p for p in read_corpus(corpus / entry["path"])}
        with capture_context() as sink:
            as_of = date.fromisoformat(entry["as_of"])
            ingest(entry["source"], entry["doc"], as_of, fetcher=fetcher)
        same = 0
        for pid, (sha, ctx) in sink.items():
            if pid not in committed:
                continue
            same += committed[pid]["sha256"] == sha
            existing[pid] = {
                "id": pid,
                "doc": entry["doc"],
                "sha256": sha,
                "headings": ctx["headings"],
                "hits": [[h.start, h.end, list(h.ids)] for h in ctx["hits"]],
            }
        stats[entry["doc"]] = {
            "committed": len(committed),
            "reingested": len(sink),
            "same_text": same,
            "missing": sorted(set(committed) - set(sink)),
        }
    with out.open("w", encoding="utf-8") as fh:
        for pid in sorted(existing, key=lambda k: (existing[k]["doc"], k)):
            fh.write(json.dumps(existing[pid], ensure_ascii=False, separators=(",", ":")) + "\n")
    return stats


def load_context(path: Path = DEFAULT_CONTEXT) -> dict[str, dict]:
    out = {}
    if not path.exists():
        return out
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            out[c["id"]] = c
    return out


def context_for(provisions: list[dict], saved: dict[str, dict]) -> tuple[dict[str, dict], int]:
    """Detector context for ``annotate``; returns (context, number of provisions without one)."""
    ctx: dict[str, dict] = {}
    missing = 0
    for p in provisions:
        c = saved.get(p["id"])
        if c is None or c["sha256"] != p["sha256"]:
            missing += 1
            continue
        ctx[p["id"]] = {
            "headings": c["headings"],
            "hits": [RefHit(s, e, tuple(ids)) for s, e, ids in c["hits"]],
        }
    return ctx, missing


def reannotate(provisions: list[dict], saved: dict[str, dict]) -> tuple[list[dict], int]:
    """Run the current detector over committed provisions in memory (input left untouched)."""
    new = copy.deepcopy(provisions)
    ctx, missing = context_for(new, saved)
    annotate(new, ctx)
    return new, missing


def reannotated_corpus(corpus: Path, context_path: Path = DEFAULT_CONTEXT) -> dict[str, list[dict]]:
    """``{relative path: re-annotated provisions}`` for every committed corpus file."""
    saved = load_context(context_path)
    return {
        f.relative_to(corpus).as_posix(): reannotate(read_corpus(f), saved)[0]
        for f in sorted(corpus.glob("*/*.jsonl"))
    }


# -- pack citations ---------------------------------------------------------------------------


def pack_citations(packs: Path, *, marker_refs: bool = False) -> dict[str, list[str]]:
    """``{provision id: [where cited]}`` from every rule's and exception's ``cites`` and every
    exception's ``handles`` entry under ``packs/``; with ``marker_refs``, ``{"<pid>#<marker id>":
    [where]}`` for the references that name a marker."""
    import yaml

    cited: dict[str, list[str]] = {}

    def add(ref: str, where: str) -> None:
        if marker_refs:
            if "#" not in ref:
                return
        else:
            ref = ref.split("#", 1)[0]
        lst = cited.setdefault(ref, [])
        if where not in lst:
            lst.append(where)

    for f in sorted(packs.glob("*/rules/*.yaml")):
        data = yaml.safe_load(f.read_text(encoding="utf-8")) or []
        rules = data if isinstance(data, list) else data.get("rules", [])
        for r in rules:
            if not isinstance(r, dict):
                continue
            where = f"{f.parent.parent.name}:{r.get('id')}"
            for c in r.get("cites") or []:
                add(c, where)
            for ex in r.get("exceptions") or []:
                for c in (ex.get("cites") or []) + (ex.get("handles") or []):
                    add(c, where)
    return cited


# -- migration report -------------------------------------------------------------------------


def _brief(m: dict) -> dict:
    text = m["text"]
    return {
        "marker_id": m["marker_id"],
        "kind": m["kind"],
        "span": m["span"],
        "text": text if len(text) <= 160 else text[:157] + "...",
    }


def migration(corpus: Path, packs: Path | None, context_path: Path = DEFAULT_CONTEXT) -> dict:
    saved = load_context(context_path)
    cited = pack_citations(packs) if packs and packs.exists() else {}
    refs = pack_citations(packs, marker_refs=True) if packs and packs.exists() else {}
    ids_before: set[str] = set()
    ids_after: set[str] = set()
    docs = []
    pack_cited = []
    totals = Counter()
    for f in sorted(corpus.glob("*/*.jsonl")):
        old = read_corpus(f)
        new, missing = reannotate(old, saved)
        added_k, removed_k = Counter(), Counter()
        n_add = n_rem = n_same = n_recl = 0
        for a, b in zip(old, new, strict=True):
            ma = {m["marker_id"]: m for m in a["exception_markers"]}
            mb = {m["marker_id"]: m for m in b["exception_markers"]}
            ids_before.update(f"{a['id']}#{k}" for k in ma)
            ids_after.update(f"{b['id']}#{k}" for k in mb)
            add = [mb[k] for k in mb if k not in ma]
            rem = [ma[k] for k in ma if k not in mb]
            same = [k for k in mb if k in ma]
            recl = [
                {"marker_id": k, "old_kind": ma[k]["kind"], "new_kind": mb[k]["kind"]}
                for k in same
                if ma[k]["kind"] != mb[k]["kind"]
            ]
            n_recl += len(recl)
            n_add += len(add)
            n_rem += len(rem)
            n_same += len(same)
            added_k.update(m["kind"] for m in add)
            removed_k.update(m["kind"] for m in rem)
            if a["id"] in cited:
                pack_cited.append(
                    {
                        "id": a["id"],
                        "cited_by": cited[a["id"]],
                        "new_markers": [_brief(m) for m in add],
                        "removed_markers": [_brief(m) for m in rem],
                        "unchanged_marker_ids": same,
                        "reclassified": recl,
                    }
                )
        before = Counter(m["kind"] for p in old for m in p["exception_markers"])
        after = Counter(m["kind"] for p in new for m in p["exception_markers"])
        docs.append(
            {
                "path": f.relative_to(corpus).as_posix(),
                "doc": old[0]["doc"] if old else f.stem,
                "provisions": len(old),
                "provisions_without_context": missing,
                "markers_before": sum(before.values()),
                "markers_after": sum(after.values()),
                "added": n_add,
                "removed": n_rem,
                "unchanged": n_same,
                "reclassified": n_recl,
                "added_by_kind": dict(sorted(added_k.items())),
                "removed_by_kind": dict(sorted(removed_k.items())),
                "before_by_kind": dict(sorted(before.items())),
                "after_by_kind": dict(sorted(after.items())),
            }
        )
        totals.update(
            {"added": n_add, "removed": n_rem, "unchanged": n_same, "reclassified": n_recl}
        )
    known = {p["id"] for f in corpus.glob("*/*.jsonl") for p in read_corpus(f)}
    affected = [
        x for x in pack_cited if x["new_markers"] or x["removed_markers"] or x["reclassified"]
    ]
    return {
        "schema": "carveout-marker-migration/1",
        "note": (
            "In-memory re-annotation of the committed corpus with the current detector; the corpus "
            "files are not rewritten. Marker ids are content hashes, so an id present before and "
            "after is the same marker."
        ),
        "totals": dict(totals),
        "docs": docs,
        "pack_cited_summary": {
            "provisions_cited": len(cited),
            "cited_not_in_corpus": sorted(set(cited) - known),
            "cited_with_changes": len(affected),
            "new_markers": sum(len(x["new_markers"]) for x in pack_cited),
            "removed_markers": sum(len(x["removed_markers"]) for x in pack_cited),
            "reclassified_markers": sum(len(x["reclassified"]) for x in pack_cited),
        },
        "pack_marker_refs": {
            "refs": len(refs),
            "resolve_before": sum(r in ids_before for r in refs),
            "resolve_after": sum(r in ids_after for r in refs),
            "lost": [
                {"ref": r, "cited_by": refs[r]}
                for r in sorted(refs)
                if r in ids_before and r not in ids_after
            ],
            "unresolved_before": sorted(r for r in refs if r not in ids_before),
        },
        "pack_cited": pack_cited,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m carveout.ingest.migrate")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("capture", help="re-ingest corpus docs and save the detector context")
    c.add_argument("--corpus", type=Path, default=Path("corpus"))
    c.add_argument("--context", type=Path, default=DEFAULT_CONTEXT)
    c.add_argument("--cache-dir", type=Path, default=None)
    c.add_argument("--doc", action="append", default=None)
    r = sub.add_parser("report", help="write the marker migration report")
    r.add_argument("--corpus", type=Path, default=Path("corpus"))
    r.add_argument("--packs", type=Path, default=Path("packs"))
    r.add_argument("--context", type=Path, default=DEFAULT_CONTEXT)
    r.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = ap.parse_args(argv)
    if args.cmd == "capture":
        from .http import Fetcher

        fetcher = Fetcher(args.cache_dir)
        try:
            stats = capture(args.corpus, args.context, fetcher, args.doc)
        finally:
            fetcher.close()
        print(json.dumps(stats, indent=2))
        return 0
    rep = migration(args.corpus, args.packs, args.context)
    args.out.write_text(json.dumps(rep, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    refs = {k: v for k, v in rep["pack_marker_refs"].items() if k != "unresolved_before"}
    refs["lost"] = len(refs["lost"])
    summary = {k: v for k, v in rep["pack_cited_summary"].items() if k != "cited_not_in_corpus"}
    print(json.dumps({"totals": rep["totals"], **summary, "pack_marker_refs": refs}, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
