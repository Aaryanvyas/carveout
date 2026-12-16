"""Recall/precision of the exception-marker detector against hand labels.

Labels (``tests/ingest/fixtures/labels.jsonl``, built by ``fixtures/make_labels.py``; the labelling
rule is in that file's docstring): one provision per line with its verbatim text, ``exemption``
(the provision itself states an exemption/exclusion/safe harbour, is the top provision under an
exemption heading, or is listed under an excluding lead-in) and ``carve_outs`` (each an anchor
phrase, its char span and the SEMANTICS.md kind a reviewer would give it).

Scoring units are clause carve-outs plus exemption provisions:

* a gold clause carve-out is found when some predicted clause marker overlaps its span;
* a gold exemption provision is found when the provision has an ``exemption`` marker;
* a predicted clause marker is correct when it overlaps a gold carve-out; a predicted
  ``exemption`` marker is correct when the provision is labelled ``exemption``.

Recall is reported per gold kind and per source, precision per predicted kind and per source,
each with counts and a Wilson 95% interval.

Splits: ``dev`` (v1 tuning set and v2 purposive examples, incl. the misses pack authors reported),
``tune`` (40% of the seeded v2 random sample), ``heldout_v1`` (v1 held-out) and ``heldout`` (60% of
the v2 random sample, labelled text-only before detector output was seen and scored after tuning;
see ``fixtures/draw_sample.py``).

Predictions come from re-running the *current* detector over the committed corpus in memory with
the saved detector context (``migrate.reannotate``); ``--committed`` scores the markers stored in
the committed corpus instead (the detector that produced it).

    python -m lexcore.ingest.eval [--labels PATH] [--corpus DIR] [--committed] [--lenient]
                                     [--show]
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path

from .core import read_corpus
from .markers import detect_markers

DEFAULT_LABELS = Path("tests/ingest/fixtures/labels.jsonl")


def _overlap(a: list[int], b: list[int]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def load_labels(path: Path) -> list[dict]:
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def predictions(
    labels: list[dict], corpus: Path | None, *, committed: bool = False, context: Path | None = None
) -> dict[str, list[dict]]:
    """Markers per labelled provision.

    Provisions whose text is unchanged in the corpus are scored with the real pipeline context
    (ancestor headings, resolved refs, exclusion-list propagation): the current detector re-run in
    memory, or with ``committed=True`` the markers stored in the corpus. Otherwise the detector runs
    on the label text alone."""
    from .migrate import DEFAULT_CONTEXT, load_context, reannotate

    by_id: dict[str, dict] = {}
    if corpus and corpus.exists():
        saved = None if committed else load_context(context or DEFAULT_CONTEXT)
        wanted = {lab["id"] for lab in labels}
        for f in sorted(corpus.glob("*/*.jsonl")):
            provs = read_corpus(f)
            if not wanted & {p["id"] for p in provs}:
                continue
            if saved is not None:
                provs = reannotate(provs, saved)[0]
            for p in provs:
                by_id[p["id"]] = p
    out = {}
    for lab in labels:
        p = by_id.get(lab["id"])
        if p is not None and p["sha256"] == lab["sha256"]:
            out[lab["id"]] = p["exception_markers"]
        else:
            out[lab["id"]] = detect_markers(
                lab["text"],
                provision_id=lab["id"],
                kind=lab["kind"],
                headings=[lab.get("heading", "")],
            )
    return out


def wilson(k: int, n: int, z: float = 1.959964) -> list[float] | None:
    """Wilson score interval for k successes in n trials (None when n == 0)."""
    if n == 0:
        return None
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return [round(max(0.0, centre - half), 3), round(min(1.0, centre + half), 3)]


def _rate(k: int, n: int) -> dict:
    return {"k": k, "n": n, "rate": round(k / n, 4) if n else None, "ci95": wilson(k, n)}


def evaluate(labels: list[dict], preds: dict[str, list[dict]], lenient: bool = False) -> dict:
    tp_gold = fn = tp_pred = fp = 0
    kind_ok = kind_total = 0
    misses: list[dict] = []
    false_pos: list[dict] = []
    per_kind = defaultdict(lambda: Counter())
    per_pred_kind = defaultdict(lambda: Counter())
    per_source = defaultdict(lambda: Counter())
    for lab in labels:
        src = per_source[lab["source"]]
        ms = preds[lab["id"]]
        clause = [m for m in ms if m["kind"] != "exemption"]
        has_ex = any(m["kind"] == "exemption" for m in ms)
        for g in lab["carve_outs"]:
            hit = [m for m in clause if _overlap(m["span"], g["span"])]
            found = bool(hit) or (lenient and has_ex)
            per_kind[g["kind"]]["gold"] += 1
            src["gold"] += 1
            if found:
                tp_gold += 1
                src["found"] += 1
                per_kind[g["kind"]]["found"] += 1
                if hit:
                    kind_total += 1
                    kind_ok += any(m["kind"] == g["kind"] for m in hit)
            else:
                fn += 1
                misses.append({"id": lab["id"], "kind": g["kind"], "anchor": g["anchor"]})
        per_kind["exemption"]["gold"] += int(lab["exemption"])
        src["gold"] += int(lab["exemption"])
        if lab["exemption"]:
            if has_ex:
                tp_gold += 1
                src["found"] += 1
                per_kind["exemption"]["found"] += 1
            else:
                fn += 1
                misses.append({"id": lab["id"], "kind": "exemption", "anchor": lab["text"][:60]})
        for m in clause:
            per_pred_kind[m["kind"]]["pred"] += 1
            src["pred"] += 1
            if any(_overlap(m["span"], g["span"]) for g in lab["carve_outs"]):
                tp_pred += 1
                per_pred_kind[m["kind"]]["ok"] += 1
                src["ok"] += 1
            else:
                fp += 1
                false_pos.append({"id": lab["id"], "kind": m["kind"], "text": m["text"][:70]})
        for m in ms:
            if m["kind"] == "exemption":
                per_pred_kind["exemption"]["pred"] += 1
                src["pred"] += 1
                if lab["exemption"]:
                    tp_pred += 1
                    per_pred_kind["exemption"]["ok"] += 1
                    src["ok"] += 1
                else:
                    fp += 1
                    false_pos.append({"id": lab["id"], "kind": "exemption", "text": m["text"][:70]})
    recall = tp_gold / (tp_gold + fn) if tp_gold + fn else 1.0
    precision = tp_pred / (tp_pred + fp) if tp_pred + fp else 1.0
    return {
        "provisions": len(labels),
        "gold_units": tp_gold + fn,
        "gold_clause_carve_outs": sum(len(lab["carve_outs"]) for lab in labels),
        "gold_exemption_provisions": sum(1 for lab in labels if lab["exemption"]),
        "predicted_markers": tp_pred + fp,
        "recall": round(recall, 4),
        "precision": round(precision, 4),
        "kind_accuracy": round(kind_ok / kind_total, 4) if kind_total else None,
        "recall_ci95": wilson(tp_gold, tp_gold + fn),
        "precision_ci95": wilson(tp_pred, tp_pred + fp),
        "recall_by_kind": {k: _rate(v["found"], v["gold"]) for k, v in sorted(per_kind.items())},
        "precision_by_kind": {
            k: _rate(v["ok"], v["pred"]) for k, v in sorted(per_pred_kind.items())
        },
        "by_source": {
            k: {"recall": _rate(v["found"], v["gold"]), "precision": _rate(v["ok"], v["pred"])}
            for k, v in sorted(per_source.items())
        },
        "misses": misses,
        "false_positives": false_pos,
    }


SPLITS = ("all", "dev", "tune", "heldout_v1", "heldout_a", "heldout_b", "heldout")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m lexcore.ingest.eval")
    ap.add_argument("--labels", type=Path, default=DEFAULT_LABELS)
    ap.add_argument("--corpus", type=Path, default=Path("corpus"))
    ap.add_argument("--committed", action="store_true", help="score committed corpus markers")
    ap.add_argument("--split", action="append", default=None, help="only these splits")
    ap.add_argument("--lenient", action="store_true")
    ap.add_argument("--show", action="store_true", help="list misses and false positives")
    args = ap.parse_args(argv)
    labels = load_labels(args.labels)
    preds = predictions(labels, args.corpus, committed=args.committed)
    report = {}
    for split in args.split or SPLITS:
        subset = [x for x in labels if split == "all" or x.get("split", "dev") == split]
        if not subset:
            continue
        res = evaluate(subset, preds, lenient=args.lenient)
        if not args.show:
            res["misses"] = len(res["misses"])
            res["false_positives"] = len(res["false_positives"])
        report[split] = res
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
