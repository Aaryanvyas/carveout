"""Re-ingestion diff: what changed between two corpus files (or two corpus directories).

A provision is *changed* when its sha256 differs; rules citing it must drop to ``draft``
(SEMANTICS.md lint 3). Marker changes are reported separately: a new marker on an unchanged
provision is a newly detected carve-out that rules citing the provision must handle
(SEMANTICS.md lint 1).

    python -m lexcore.ingest.diff OLD.jsonl NEW.jsonl [--json]
    python -m lexcore.ingest.diff old-corpus/ corpus/
Exit status: 0 no differences, 1 differences found.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import read_corpus


def _markers(p: dict) -> dict[str, dict]:
    return {m["marker_id"]: m for m in p.get("exception_markers", [])}


def diff_provisions(old: list[dict], new: list[dict]) -> dict:
    o = {p["id"]: p for p in old}
    n = {p["id"]: p for p in new}
    out = {"added": [], "removed": [], "changed": [], "markers": [], "unchanged": 0}
    for pid in n.keys() - o.keys():
        out["added"].append(
            {"id": pid, "sha256": n[pid]["sha256"], "markers": sorted(_markers(n[pid]))}
        )
    for pid in o.keys() - n.keys():
        out["removed"].append({"id": pid, "sha256": o[pid]["sha256"]})
    for pid in o.keys() & n.keys():
        a, b = o[pid], n[pid]
        if a["sha256"] != b["sha256"]:
            out["changed"].append({"id": pid, "old_sha256": a["sha256"], "new_sha256": b["sha256"]})
        ma, mb = _markers(a), _markers(b)
        added = sorted(mb.keys() - ma.keys())
        removed = sorted(ma.keys() - mb.keys())
        modified = sorted(
            k
            for k in ma.keys() & mb.keys()
            if (ma[k]["kind"], ma[k]["span"], ma[k]["refs"])
            != (mb[k]["kind"], mb[k]["span"], mb[k]["refs"])
        )
        if added or removed or modified:
            out["markers"].append(
                {
                    "id": pid,
                    "added": [
                        {"marker_id": k, "kind": mb[k]["kind"], "text": mb[k]["text"]}
                        for k in added
                    ],
                    "removed": [
                        {"marker_id": k, "kind": ma[k]["kind"], "text": ma[k]["text"]}
                        for k in removed
                    ],
                    "modified": [
                        {
                            "marker_id": k,
                            "old": {x: ma[k][x] for x in ("kind", "span", "refs")},
                            "new": {x: mb[k][x] for x in ("kind", "span", "refs")},
                        }
                        for k in modified
                    ],
                }
            )
        if a["sha256"] == b["sha256"] and not (added or removed or modified):
            out["unchanged"] += 1
    for key in ("added", "removed", "changed", "markers"):
        out[key].sort(key=lambda x: x["id"])
    return out


def diff_paths(old: Path, new: Path) -> dict[str, dict]:
    if old.is_dir() or new.is_dir():
        names = sorted(
            {p.relative_to(old).as_posix() for p in old.glob("*/*.jsonl")}
            | {p.relative_to(new).as_posix() for p in new.glob("*/*.jsonl")}
        )
        return {
            name: diff_provisions(read_corpus(old / name), read_corpus(new / name))
            for name in names
        }
    return {new.name: diff_provisions(read_corpus(old), read_corpus(new))}


def has_changes(d: dict) -> bool:
    return any(d[k] for k in ("added", "removed", "changed", "markers"))


def render(name: str, d: dict) -> str:
    lines = [
        f"== {name}: +{len(d['added'])} -{len(d['removed'])} ~{len(d['changed'])} text, "
        f"{len(d['markers'])} with marker changes, {d['unchanged']} unchanged"
    ]
    lines += [f"  + {x['id']}" for x in d["added"]]
    lines += [f"  - {x['id']}" for x in d["removed"]]
    lines += [
        f"  ~ {x['id']}  {x['old_sha256'][:12]} -> {x['new_sha256'][:12]}"
        "  (rules citing this drop to draft)"
        for x in d["changed"]
    ]
    for x in d["markers"]:
        for m in x["added"]:
            lines.append(f"  m+ {x['id']}#{m['marker_id']} [{m['kind']}] {m['text'][:70]!r}")
        for m in x["removed"]:
            lines.append(f"  m- {x['id']}#{m['marker_id']} [{m['kind']}] {m['text'][:70]!r}")
        for m in x["modified"]:
            lines.append(f"  m~ {x['id']}#{m['marker_id']} {m['old']} -> {m['new']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m lexcore.ingest.diff", description=__doc__.splitlines()[0]
    )
    ap.add_argument("old", type=Path)
    ap.add_argument("new", type=Path)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)
    result = diff_paths(args.old, args.new)
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        for name, d in result.items():
            print(render(name, d))
    return 1 if any(has_changes(d) for d in result.values()) else 0


if __name__ == "__main__":
    sys.exit(main())
