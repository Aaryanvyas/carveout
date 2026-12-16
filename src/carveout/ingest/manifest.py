"""``corpus/MANIFEST.json``: one entry per corpus file, deterministic (no timestamps)."""

from __future__ import annotations

import hashlib
import json
import os
from collections import Counter
from pathlib import Path

from .core import read_corpus
from .markers import MARKER_KINDS

ATTRIBUTION = {
    "ecfr": "US Government work (eCFR, Office of the Federal Register / GPO); public domain.",
    "legislation-uk": (
        "Contains public sector information licensed under the Open Government Licence v3.0."
    ),
    "eurlex": (
        "© European Union, https://eur-lex.europa.eu/ "
        "(reuse under Commission Decision 2011/833/EU)."
    ),
    "fca-handbook": (
        "FCA Handbook © Financial Conduct Authority; "
        "text withheld (store_text=false) pending reuse terms."
    ),
    "uscode": "US Government work; public domain.",
}


def doc_entry(path: Path, root: Path) -> dict:
    provs = read_corpus(path)
    kinds = Counter(p["kind"] for p in provs)
    markers = Counter(m["kind"] for p in provs for m in p.get("exception_markers", []))
    as_ofs = sorted({p["as_of"] for p in provs})
    digest = hashlib.sha256(
        "\n".join(f"{p['id']} {p['sha256']}" for p in provs).encode()
    ).hexdigest()
    source = provs[0]["source"] if provs else path.parent.name
    entry = {
        "path": path.relative_to(root).as_posix(),
        "source": source,
        "doc": provs[0]["doc"] if provs else path.stem,
        "as_of": as_ofs[-1] if as_ofs else None,
        "licence": provs[0]["licence"] if provs else None,
        "store_text": all(p.get("store_text", True) for p in provs),
        "attribution": ATTRIBUTION.get(source),
        "provisions": len(provs),
        "provisions_by_kind": dict(sorted(kinds.items())),
        "provisions_with_markers": sum(1 for p in provs if p.get("exception_markers")),
        "markers": sum(markers.values()),
        "markers_by_kind": {k: markers.get(k, 0) for k in MARKER_KINDS},
        "content_digest": digest,
    }
    if len(as_ofs) > 1:
        entry["as_of_values"] = as_ofs
    return entry


def build_manifest(root: str | os.PathLike) -> dict:
    root = Path(root)
    docs = [doc_entry(p, root) for p in sorted(root.glob("*/*.jsonl"))]
    totals = Counter()
    for d in docs:
        totals.update(d["markers_by_kind"])
    return {
        "schema": "carveout-corpus-manifest/1",
        "docs": docs,
        "totals": {
            "docs": len(docs),
            "provisions": sum(d["provisions"] for d in docs),
            "markers": sum(d["markers"] for d in docs),
            "markers_by_kind": {k: totals.get(k, 0) for k in MARKER_KINDS},
        },
    }


def write_manifest(root: str | os.PathLike) -> Path:
    path = Path(root) / "MANIFEST.json"
    path.write_text(
        json.dumps(build_manifest(root), indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return path


if __name__ == "__main__":  # python -m carveout.ingest.manifest [corpus-dir]
    import sys

    print(write_manifest(sys.argv[1] if len(sys.argv) > 1 else "corpus"))
