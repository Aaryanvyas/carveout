"""Draw the v2 evaluation sample (seeded, stratified by source x provision kind).

Procedure (recorded in labels.jsonl via the ``split``/``sample`` fields and in eval.py):

1. Frame: every committed corpus provision with non-empty text that is not already labelled and was
   not displayed with its markers while the v2 work was being scoped (``SEEN``).
2. Stratum quotas below; within a stratum, ``random.Random(SEED).sample`` over ids in sorted order.
3. Split: the drawn ids are shuffled with ``random.Random(SEED + 1)``; the first 40% are ``tune``
   (may be used to improve the detector), the rest ``heldout`` (scored once, after tuning).
4. The sample was printed text-only (``--print``: id, kind, heading, text; no markers) and labelled
   by reading it, before the detector's output on any sampled provision was looked at.

    python tests/ingest/fixtures/draw_sample.py [--b | --c] [--print]

Sample B (``--b``) and sample C (``--c``) were drawn the same way, without a tune share, each
after the detector version it scores was frozen and committed.
"""

import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SEED = 20261215
QUOTA = {
    ("ecfr", "definition"): 25,
    ("ecfr", "guidance"): 10,
    ("ecfr", "rule"): 45,
    ("eurlex", "definition"): 12,
    ("eurlex", "recital"): 15,
    ("eurlex", "rule"): 53,
    ("legislation-uk", "definition"): 22,
    ("legislation-uk", "rule"): 58,
}
TUNE_FRACTION = 0.4
# provisions whose markers were printed while scoping the v2 work (excluded from the frame)
SEEN = {
    "ecfr:17-CFR-230.144",
    "ecfr:17-CFR-230.144[preliminary-note]",
    "ecfr:17-CFR-230.144(a)",
    "ecfr:17-CFR-230.144(e)",
    "ecfr:17-CFR-230.144(e)(1)",
    "ecfr:17-CFR-230.501",
    "ecfr:17-CFR-230.501(a)",
    "ecfr:17-CFR-230.501(a)(1)",
    "ecfr:17-CFR-230.501(a)(12)(i)",
    "ecfr:17-CFR-230.501(a)(12)(ii)",
    "ecfr:17-CFR-230.506",
    "ecfr:17-CFR-230.506(a)",
    "ecfr:17-CFR-230.506(b)",
    "ecfr:17-CFR-230.506(d)(1)(ii)",
    "ecfr:17-CFR-230.506(d)(1)(ii)(A)",
    "ecfr:17-CFR-240.15c3-5",
    "ecfr:17-CFR-240.15c3-5(a)",
    "ecfr:17-CFR-240.15c3-5(a)(1)",
    "ecfr:17-CFR-240.15c3-5(c)(2)",
    "ecfr:17-CFR-240.15c3-5(c)(2)(i)",
    "ecfr:17-CFR-240.15l-1",
    "ecfr:17-CFR-240.15l-1(a)",
    "ecfr:17-CFR-240.15l-1(a)(1)",
    "ecfr:17-CFR-240.15l-1(a)(2)(iii)",
    "ecfr:17-CFR-240.15l-1(a)(2)(iii)(A)",
    "ecfr:17-CFR-275.206(4)-1",
    "ecfr:17-CFR-275.206(4)-1(a)",
    "ecfr:17-CFR-275.206(4)-1(a)(1)",
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)(B)",
    "ecfr:17-CFR-275.206(4)-1(e)(1)(i)(C)",
    "eurlex:32023R1114:rec1",
    "eurlex:32023R1114:rec2",
    "eurlex:32023R1114:rec3",
    "eurlex:32023R1114:art63(5)(a)",
    "eurlex:32023R1114:art63(5)(b)",
    "legislation-uk:ukpga/2000/8/section/21",
    "legislation-uk:ukpga/2000/8/section/21(1)",
    "legislation-uk:ukpga/2000/8/section/21(1)(a)",
    "legislation-uk:ukpga/2000/8/section/21(6)(d)",
    "legislation-uk:ukpga/2000/8/section/21(7)",
    "legislation-uk:uksi/2005/1529/article/1",
    "legislation-uk:uksi/2005/1529/article/2",
    "legislation-uk:uksi/2005/1529/article/2(1)",
    "legislation-uk:uksi/2005/1529/article/71(1)(e)",
    "legislation-uk:uksi/2005/1529/article/71(2)",
}
# corpus files that existed when the sample was drawn (later additions are not in the frame)
FRAME_FILES = (
    "ecfr/17-CFR-230.144.jsonl",
    "ecfr/17-CFR-230.501.jsonl",
    "ecfr/17-CFR-230.506.jsonl",
    "ecfr/17-CFR-240.15c3-5.jsonl",
    "ecfr/17-CFR-240.15l-1.jsonl",
    "ecfr/17-CFR-275.206-4-1.jsonl",
    "eurlex/32023R1114.jsonl",
    "legislation-uk/ukpga-2000-8-section-21.jsonl",
    "legislation-uk/uksi-2005-1529.jsonl",
)


def corpus() -> dict[str, dict]:
    out = {}
    for name in FRAME_FILES:
        path = ROOT / "vendor" / "lexcore" / "corpus" / name
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                p = json.loads(line)
                out[p["id"]] = p
    return out


def draw(already_labelled: set[str]) -> dict[str, str]:
    """``{provision id: "tune" | "heldout"}``."""
    provs = corpus()
    picked: list[str] = []
    for (source, kind), n in sorted(QUOTA.items()):
        frame = sorted(
            pid
            for pid, p in provs.items()
            if p["source"] == source
            and p["kind"] == kind
            and p["text"].strip()
            and pid not in already_labelled
            and pid not in SEEN
        )
        picked += random.Random(f"{SEED}:{source}:{kind}").sample(frame, n)
    order = sorted(picked)
    random.Random(SEED + 1).shuffle(order)
    cut = round(len(order) * TUNE_FRACTION)
    return {pid: ("tune" if i < cut else "heldout") for i, pid in enumerate(order)}


# Held-out B (detector v2.1). The v2 held-out sample above ("heldout_a") was scored once with the
# frozen detector v2.0 (commit 8ef2750); its misses were then used to tune v2.1, so it became tuning
# data. Sample B is a fresh draw from the same frame minus everything labelled so far, scored once
# with v2.1 frozen. All of it is held out.
SEED_B = 20261216
QUOTA_B = {
    ("ecfr", "definition"): 15,
    ("ecfr", "guidance"): 7,
    ("ecfr", "rule"): 28,
    ("eurlex", "definition"): 8,
    ("eurlex", "recital"): 10,
    ("eurlex", "rule"): 32,
    ("legislation-uk", "definition"): 15,
    ("legislation-uk", "rule"): 35,
}


def draw_b(
    already_labelled: set[str],
    seed: int = SEED_B,
    exclude: frozenset = frozenset(),
    quota: dict | None = None,
) -> list[str]:
    provs = corpus()
    picked: list[str] = []
    for (source, kind), n in sorted((quota or QUOTA_B).items()):
        frame = sorted(
            pid
            for pid, p in provs.items()
            if p["source"] == source
            and p["kind"] == kind
            and p["text"].strip()
            and pid not in already_labelled
            and pid not in SEEN
            and pid not in exclude
        )
        picked += random.Random(f"{seed}:{source}:{kind}").sample(frame, n)
    return sorted(picked)


V1_IDS_PATH = Path(__file__).parent / "labels_v1_ids.txt"


def v1_ids() -> set[str]:
    return set(V1_IDS_PATH.read_text(encoding="utf-8").split())


def labelled_before_b() -> set[str]:
    """Everything labelled before sample B was drawn (v1, v2 random, v2 purposive)."""
    return set((Path(__file__).parent / "labels_before_b_ids.txt").read_text().split())


# Sample C: drawn after detector v2.2 (fixes from sample B) was frozen; same quotas as B. Besides
# everything labelled before it, the frame excludes the provisions whose text was searched while
# writing the v2.2 fixes (corpus-wide greps for "despite", "to which ... does not apply" and
# "(but need not)").
SEED_C = 20261217
# B's quotas, except that only 3 eCFR guidance provisions were left unlabelled
QUOTA_C = {**QUOTA_B, ("ecfr", "guidance"): 3, ("ecfr", "rule"): 32}
SEEN_V22 = frozenset(
    {
        "eurlex:32023R1114:rec19",
        "eurlex:32023R1114:art37(10)",
        "eurlex:32023R1114:art102(2)",
        "eurlex:32023R1114:rec103",
        "legislation-uk:uksi/2005/1529/article/16(1A)(b)",
        "legislation-uk:uksi/2005/1529/article/16(1A)(c)",
        "legislation-uk:uksi/2005/1529/article/16(2)(a)(ii)",
        "legislation-uk:uksi/2005/1529/article/28B(1)(b)(ii)",
        "legislation-uk:uksi/2005/1529/article/55(1)(a)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(3)(c)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(3)(e)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/15A(3)(i)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/21(2)(a)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/21(3)(a)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/22(1B)(a)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/22(1C)(a)",
        "legislation-uk:uksi/2005/1529/schedule/1/paragraph/23(4A)(a)",
    }
)


def labelled_before_c() -> set[str]:
    return set((Path(__file__).parent / "labels_before_c_ids.txt").read_text().split())


def draw_c() -> list[str]:
    return draw_b(labelled_before_c(), seed=SEED_C, exclude=SEEN_V22, quota=QUOTA_C)


if __name__ == "__main__":
    split = draw(v1_ids())
    if "--b" in sys.argv:
        split = dict.fromkeys(draw_b(labelled_before_b()), "heldout")
    if "--c" in sys.argv:
        split = dict.fromkeys(draw_c(), "heldout")
    if "--print" in sys.argv:
        # text-only view for labelling: heading chain and the parent's text, never markers
        provs = corpus()
        ctx = {}
        for line in (Path(__file__).parent / "detector_context.jsonl").open(encoding="utf-8"):
            c = json.loads(line)
            ctx[c["id"]] = c["headings"]
        by_path = {(p["doc"], tuple(p["path"])): p for p in provs.values()}
        for pid in sorted(split, key=lambda k: (split[k], k)):
            p = provs[pid]
            parent = by_path.get((p["doc"], tuple(p["path"][:-1])))
            print(f"### {pid} [{split[pid]}] kind={p['kind']}")
            print(f"  headings: {' < '.join(ctx.get(pid, [p['heading']]))}")
            if parent is not None and parent["text"]:
                print(f"  parent: ...{parent['text'][-160:]}")
            print(p["text"])
            print()
    else:
        print(json.dumps(split, indent=1))
