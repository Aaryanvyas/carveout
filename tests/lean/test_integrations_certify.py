"""`carveout.certify` and the docs snippet that uses it (docs/integrations.md, "Certify a decision
in Lean"). Needs Lean 4; runs in the CI lean job."""

from __future__ import annotations

import contextlib
import io
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs" / "integrations.md"

pytestmark = pytest.mark.skipif(
    shutil.which("lake") is None and not (Path.home() / ".elan" / "bin" / "lake").exists(),
    reason="lake (Lean 4) not installed",
)


def _snippet(name: str) -> str:
    m = re.search(
        rf"<!-- snippet: {name} -->\n```\w*\n(.*?)\n```", DOCS.read_text(encoding="utf-8"), re.S
    )
    assert m, name
    return m.group(1)


def test_certify_snippet():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        exec(compile(_snippet("python-certify"), "<docs snippet>", "exec"), {})
    verdict, decision_id, cert_sha = out.getvalue().split()
    assert verdict == "not_applicable" and len(decision_id) == 64 and len(cert_sha) == 64


def test_certify_api():
    import carveout

    pack = carveout.load_pack("us-rule-144")
    facts = json.loads(json.dumps(_rule_144_facts()))
    cert = carveout.certify(pack, facts, require_approved=False)
    assert cert.passed and cert.decision.verdict is carveout.Verdict.VIOLATION
    assert cert.expected["verdict"] == "violation"
    assert cert.to_dict()["decision_id"] == cert.decision.decision_id
    # A bare verdict pins only the verdict; a wrong one fails the kernel check.
    assert carveout.certify(pack, facts, require_approved=False, expect="violation").passed
    wrong = carveout.certify(pack, facts, require_approved=False, expect="compliant")
    assert not wrong.passed and "output" in wrong.to_dict()


def test_cli_certify_expect_bare_verdict():
    """Regression: `--expect violation` used to fail with a JSON decode error."""
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "carveout.cli",
            "certify",
            "us-rule-144",
            "--facts",
            str(ROOT / "examples" / "rule-144-resale.yaml"),
            "--no-require-approved",
            "--expect",
            "violation",
            "--json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert json.loads(proc.stdout)["passed"] is True


def _rule_144_facts() -> dict:
    import yaml

    return yaml.safe_load((ROOT / "examples" / "rule-144-resale.yaml").read_text())
