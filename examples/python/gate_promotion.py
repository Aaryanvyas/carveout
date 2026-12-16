"""Gate a UK financial promotion before a fintech backend sends it.

The backend describes the promotion as facts, asks carveout for a decision, sends only on
``compliant``, and stores the decision record (keyed by its ``decision_id``) for audit.

    uv run python examples/python/gate_promotion.py examples/python/promotion.yaml
    uv run python examples/python/gate_promotion.py examples/python/promotion.yaml \
        --no-require-approved --audit-dir audit/

Exit code 0 means "send", 1 means "hold". Draft rules, no legal review: every bundled rule is
draft, so with the default ``require_approved=True`` every promotion is held for a human.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

import carveout

# Load the pack once at startup; checks against a loaded pack are fast and thread-safe to read.
PACK: carveout.Pack = carveout.load_pack("uk-financial-promotion")


@dataclass(frozen=True)
class GateResult:
    send: bool  # True only when the verdict is "compliant"
    verdict: carveout.Verdict
    decision_id: str
    reasons: list[str]
    citations: list[str]  # provision ids behind the findings, e.g. FSMA 2000 s21(1)
    record: dict[str, Any]  # the full decision record, for the audit log


def gate_promotion(facts: Mapping[str, Any], *, require_approved: bool = True) -> GateResult:
    """Decide whether a promotion may be sent. Unknown facts (missing or None) never pass."""
    decision = carveout.check(PACK, facts, require_approved=require_approved)
    return GateResult(
        send=decision.is_compliant(),
        verdict=decision.verdict,
        decision_id=decision.decision_id,
        reasons=list(decision.reasons),
        citations=sorted({c.id for f in decision.findings for c in f.cites}),
        record=decision.to_record(),
    )


def store_record(result: GateResult, audit_dir: Path) -> Path:
    """Write the decision record as ``<decision_id>.json``. The same facts on the same pack and
    engine version give the same id, so a re-check overwrites the file with the same content."""
    audit_dir.mkdir(parents=True, exist_ok=True)
    path = audit_dir / f"{result.decision_id}.json"
    path.write_text(json.dumps(result.record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def main(argv: Sequence[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("facts", type=Path, help="YAML or JSON facts describing the promotion")
    ap.add_argument("--no-require-approved", dest="require_approved", action="store_false")
    ap.add_argument("--audit-dir", type=Path, help="store the decision record here")
    args = ap.parse_args(argv)

    facts = yaml.safe_load(args.facts.read_text(encoding="utf-8")) or {}
    try:
        result = gate_promotion(facts, require_approved=args.require_approved)
    except carveout.InputError as e:  # an undeclared fact or an ill-typed value
        print(f"invalid facts: {e}", file=sys.stderr)
        return 2
    if args.audit_dir is not None:
        store_record(result, args.audit_dir)
    summary = {
        "send": result.send,
        "verdict": result.verdict.value,
        "decision_id": result.decision_id,
        "citations": result.citations,
        "reasons": result.reasons,
    }
    print(json.dumps(summary, indent=2))
    return 0 if result.send else 1


if __name__ == "__main__":
    sys.exit(main())
