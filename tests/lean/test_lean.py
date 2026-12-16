"""End-to-end: export -> `lake build` -> axiom audit -> certificates -> differential test."""

from __future__ import annotations

import json
import os
import re
import shutil
import statistics
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from carveout.lean import certify, difftest, export, reference

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parents[2]
TEMPLATES = ROOT / "src" / "carveout" / "lean" / "templates"
STD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def axioms_report(project: Path, file: str) -> dict[str, set[str]]:
    proc, _ = export.run_lake(project, "env", "lean", file)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    out: dict[str, set[str]] = {}
    for line in proc.stdout.splitlines():
        m = re.match(r"'(.+)' depends on axioms: \[(.*)\]", line)
        if m:
            out[m.group(1)] = {a.strip() for a in m.group(2).split(",")}
            continue
        m = re.match(r"'(.+)' does not depend on any axioms", line)
        if m:
            out[m.group(1)] = set()
    return out


def test_templates_have_no_escape_hatches():
    for f in TEMPLATES.rglob("*.lean"):
        code = re.sub(r"/-.*?-/", "", f.read_text(), flags=re.S)  # strip comments/docstrings
        code = re.sub(r"--.*", "", code)
        for bad in ("sorry", "native_decide", "axiom ", "admit", "implemented_by", "extern"):
            assert bad not in code, f"{f.name} uses {bad}"


def test_generic_theorems_axiom_audit(built_projects):
    rep = axioms_report(built_projects["synthetic"], "Carveout/Audit.lean")
    assert len(rep) >= 25
    for name, axs in rep.items():
        assert axs <= STD_AXIOMS, (name, axs)


@pytest.mark.parametrize("name", ["synthetic", "uk-crypto-promotions", "no-approval"])
def test_pack_checks_axiom_audit(built_projects, name):
    project = built_projects[name]
    lint = json.loads((project / "lint.json").read_text())
    rep = axioms_report(project, "CarveoutPack/Audit.lean")
    assert set(rep) == set(lint["theorems"])
    for thm, axs in rep.items():
        assert axs <= STD_AXIOMS, (thm, axs)
    generated = (project / "CarveoutPack" / "Pack.lean").read_text() + (
        project / "CarveoutPack" / "Checks.lean"
    ).read_text()
    assert "sorry" not in generated and "native_decide" not in generated


def test_uk_lint_theorems(built_projects):
    lint = json.loads((built_projects["uk-crypto-promotions"] / "lint.json").read_text())
    pairs = {tuple(sorted(p)) for p in lint["exclusive_pairs"]}
    assert (
        tuple(
            sorted(["uk.cobs.4.12A.13R.missing_warning", "uk.cobs.4.12A.13R.warning_not_compliant"])
        )
        in pairs
    )
    assert (
        tuple(
            sorted(
                ["uk.cobs.4.12B.appropriateness_missing", "uk.cobs.4.12B.appropriateness_failed"]
            )
        )
        in pairs
    )
    assert (
        tuple(
            sorted(
                [
                    "uk.cobs.4.12.4R.restricted_investor_cap",
                    "uk.cobs.22.6.5R.categorisation_expired",
                ]
            )
        )
        in pairs
    )
    assert lint["escalate_only_rules"] == ["uk.perg.8.37.unauthorised_communicator"]
    assert lint["unhandled_markers"] == []
    assert "CarveoutPack.Checks.markers_handled" in lint["theorems"]


def test_synthetic_lint_theorems(built_projects):
    lint = json.loads((built_projects["synthetic"] / "lint.json").read_text())
    assert lint["dead_rules"] == ["syn.dead"]
    assert lint["escalate_only_rules"] == ["syn.enum-in"]
    assert ["syn.small-amount", "syn.large-amount"] in lint["exclusive_pairs"]


def _scenarios():
    for name in ("synthetic", "uk-crypto-promotions"):
        for f in sorted((FIXTURES / name / "scenarios").glob("*.yaml")):
            for i, s in enumerate(yaml.safe_load(f.read_text())):
                yield name, f"{name}-{i}", s


@pytest.mark.parametrize(
    "name, sid, scen", list(_scenarios()), ids=lambda x: x if isinstance(x, str) else ""
)
def test_certificates(built_projects, timings, name, sid, scen):
    pdir = FIXTURES / name
    # 1. the golden expectation as written (verdict + findings mapping)
    res = certify.certify(
        pdir, scen, scen["expect"], project=built_projects[name], name=sid.replace("-", "_")
    )
    assert res.passed, res.output
    timings.setdefault("certificate_wall_s", []).append(res.wall_s)
    # 2. the whole decision, including unapproved_rules (from the reference evaluator)
    full = reference.decide(pdir, scen["facts"], scen.get("require_approved"))
    res = certify.certify(
        pdir, scen, full, project=built_projects[name], name=sid.replace("-", "_") + "_full"
    )
    assert res.passed, res.output


def test_wrong_certificate_fails(built_projects):
    pdir = FIXTURES / "uk-crypto-promotions"
    scen = next(
        s
        for s in yaml.safe_load((pdir / "scenarios" / "golden.yaml").read_text())
        if s["name"].startswith("u4")
    )
    proj = built_projects["uk-crypto-promotions"]
    assert not certify.certify(pdir, scen, '"violation"', project=proj, name="wrong").passed
    exp = {
        "verdict": "escalate",
        "findings": {
            **scen["expect"]["findings"],
            "uk.cobs.4.12B.appropriateness_missing": "escalate",
        },
    }
    assert not certify.certify(pdir, scen, exp, project=proj, name="wrong2").passed
    exp = {**scen["expect"], "unapproved_rules": ["uk.cobs.4.12.4R.restricted_investor_cap"]}
    assert not certify.certify(pdir, scen, exp, project=proj, name="wrong3").passed


def test_certify_cli(built_projects, tmp_path):
    s = yaml.safe_load((FIXTURES / "synthetic" / "scenarios" / "golden.yaml").read_text())[3]
    scen = tmp_path / "facts.yaml"
    scen.write_text(yaml.safe_dump({"facts": s["facts"]}))
    (tmp_path / "exp.json").write_text(json.dumps(s["expect"]))
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.run(
        [
            sys.executable,
            "-m",
            "carveout.lean.certify",
            str(FIXTURES / "synthetic"),
            str(scen),
            str(tmp_path / "exp.json"),
            "--project",
            str(built_projects["synthetic"]),
        ],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
    assert json.loads(proc.stdout)["passed"] is True


def test_certify_cli_with_delegation(built_projects, tmp_path, monkeypatch):
    """`carveout certify` on a delegating pack: the delegated pack is certified first and the
    parent certificate takes its verdict as an input; a wrong expectation fails."""
    from typer.testing import CliRunner

    from carveout.cli import app

    monkeypatch.setenv("CARVEOUT_LEAN_CACHE", str(tmp_path / "cache"))
    pdir = ROOT / "packs" / "uk-crypto-promotions"
    scen = yaml.safe_load((pdir / "scenarios" / "delegation.yaml").read_text())[0]
    facts = tmp_path / "facts.yaml"
    facts.write_text(yaml.safe_dump(scen["facts"]))
    runner = CliRunner()
    args = ["certify", str(pdir), "-f", str(facts), "--no-require-approved"]
    r = runner.invoke(app, [*args, "--json"])
    assert r.exit_code == 0, r.output
    out = json.loads(r.output)
    assert out["passed"] and out["expected"]["verdict"] == "compliant"
    sub = out["sub_certificates"]["uk-financial-promotion"]
    assert sub["passed"] and sub["expected"] == {"verdict": "compliant"}
    cert = Path(out["cert_file"]).read_text()
    assert "«pack:uk-financial-promotion» := some .compliant" in cert
    assert sub["cert_sha256"] in cert  # the parent names the sub-certificate it relies on
    r = runner.invoke(app, [*args, "--expect", "violation"])
    assert r.exit_code == 1


@pytest.mark.parametrize("req", [True, False], ids=["require_approved", "no_require_approved"])
@pytest.mark.parametrize("name", ["synthetic", "uk-crypto-promotions", "no-approval"])
def test_differential(built_projects, timings, name, req):
    res = difftest.run_difftest(
        FIXTURES / name,
        n=3000,
        seed=7,
        kernel=150,
        project=built_projects[name],
        require_approved=req,
    )
    timings[f"difftest[{name},require_approved={req}]"] = {
        k: res[k]
        for k in ("n", "mismatches", "verdict_counts", "lean_eval_s", "kernel_cases", "kernel_s")
    }
    assert res["mismatches"] == 0, res["examples"]
    assert res["kernel_ok"], res.get("kernel_output")
    assert set(res["verdict_counts"]) >= {"compliant", "escalate"}


def _engine_available() -> bool:
    try:
        import carveout.dsl
        import carveout.engine  # noqa: F401
    except ImportError:
        return False
    return True


_ENGINE_PROJECTS: dict[Path, Path] = {}
ENGINE_PACKS = [
    FIXTURES / n for n in ("synthetic", "uk-crypto-promotions", "no-approval")
] + sorted(p for p in (ROOT / "packs").glob("*") if (p / "pack.yaml").exists())


@pytest.mark.skipif(not _engine_available(), reason="carveout.engine (core package) not importable")
@pytest.mark.parametrize("req", [True, False], ids=["require_approved", "no_require_approved"])
@pytest.mark.parametrize("pdir", ENGINE_PACKS, ids=lambda p: p.name)
def test_differential_vs_engine(built_projects, tmp_path_factory, timings, pdir, req):
    """Three-way: carveout.engine vs the Lean model vs the reference, with the engine's effective
    rule statuses (stale citations demote to draft)."""
    if pdir not in _ENGINE_PROJECTS:
        _ENGINE_PROJECTS[pdir] = tmp_path_factory.mktemp(f"engine-{pdir.name}")
    project = _ENGINE_PROJECTS[pdir]
    res = difftest.run_engine_difftest(pdir, n=2000, seed=11, project=project, require_approved=req)
    timings[f"engine_difftest[{pdir.name},require_approved={req}]"] = {
        k: res[k]
        for k in ("n", "mismatches", "verdict_counts", "effective_statuses", "lean_eval_s")
    }
    assert res["mismatches"] == 0, res["examples"]


def test_differential_detects_a_mutated_semantics(built_projects, tmp_path):
    """Sanity check of the differential test: break `marked ↦ unknown`, expect mismatches."""
    src = built_projects["synthetic"]
    mutant = tmp_path / "mutant"
    shutil.copytree(src, mutant, ignore=shutil.ignore_patterns(".lake", "Certs", "Diff"))
    core = mutant / "Carveout" / "Core.lean"
    text = core.read_text()
    pending = "    | none => .unknown\n  | .excluded => .no\n"  # marked without `when`
    assert pending in text
    core.write_text(text.replace(pending, "    | none => .no\n  | .excluded => .no\n"))
    # proofs no longer hold
    (mutant / "Carveout" / "Theorems.lean").write_text("import Carveout.Core\n")
    (mutant / "Carveout" / "Lits.lean").write_text("import Carveout.Theorems\n")
    (mutant / "CarveoutPack" / "Checks.lean").write_text("import CarveoutPack.Pack\n")
    export.build(mutant, "CarveoutPack.Pack")
    res = difftest.run_difftest(FIXTURES / "synthetic", n=500, seed=1, kernel=0, project=mutant)
    assert res["mismatches"] > 0


def test_export_cli_rejects_bad_pack(tmp_path):
    (tmp_path / "rules").mkdir()
    (tmp_path / "pack.yaml").write_text("pack: bad\nfacts: {a: {type: bool}}\n")
    (tmp_path / "rules" / "r.yaml").write_text("- {id: r, cites: [x], violated: b}\n")
    env = {**os.environ, "PYTHONPATH": str(ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, "-m", "carveout.lean.export", str(tmp_path), str(tmp_path / "out")],
        capture_output=True,
        text=True,
        env=env,
    )
    assert proc.returncode == 2 and "undeclared fact" in proc.stderr


def test_timing_summary(timings):
    """Runs last (file order): condense certificate timings for the report."""
    ws = timings.pop("certificate_wall_s", None)
    if ws:
        timings["certificates"] = {
            "n": len(ws),
            "median_s": round(statistics.median(ws), 3),
            "max_s": round(max(ws), 3),
        }
