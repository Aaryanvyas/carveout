"""The lexcore bridges: packs whose Lean project imports a lexcore formalisation and proves the pack
agrees with it (packs/<id>/lean/LexcoreBridge.lean; see docs/lexcore.md)."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml

from carveout.lean import certify, export

ROOT = Path(__file__).resolve().parents[2]
PACKS = ROOT / "packs"
BRIDGED = {
    "us-rule-144": "Lexcore.US.CFR17.Rule144Conditions",
    "uk-financial-promotion": "Lexcore.UK.FPO.Investors",
}
STD_AXIOMS = {"propext", "Classical.choice", "Quot.sound"}


def _have_lake() -> bool:
    return shutil.which("lake") is not None or (Path.home() / ".elan" / "bin" / "lake").exists()


needs_lake = pytest.mark.skipif(not _have_lake(), reason="lake (Lean 4) not installed")


def test_bridged_packs_are_the_ones_with_a_bridge():
    found = {p.name for p in PACKS.iterdir() if export.bridge_file(p) is not None}
    assert found == set(BRIDGED)


@pytest.mark.parametrize("name", sorted(BRIDGED))
def test_bridge_contract(name):
    src = export.bridge_file(PACKS / name).read_text()
    assert f"import {BRIDGED[name]}" in src
    thms = export.bridge_theorems(src)
    assert "CarveoutPack.LexcoreBridge.agrees" in thms
    module = BRIDGED[name].removeprefix("Lexcore.").replace(".", "/")
    assert (export.TEMPLATES / "Lexcore" / f"{module}.lean").is_file()


def test_bridge_escape_hatches_are_rejected():
    ok = export.bridge_file(PACKS / "us-rule-144").read_text()
    for bad in ("sorry", "native_decide", "admit"):
        with pytest.raises(export.packio.PackError, match=bad):
            export.bridge_theorems(ok + f"\ntheorem x : True := by {bad}\n")
    with pytest.raises(export.packio.PackError, match="axiom"):
        export.bridge_theorems(ok + "\naxiom cheat : False\n")
    with pytest.raises(export.packio.PackError, match="agrees"):
        export.bridge_theorems(ok.replace("theorem agrees", "theorem agrees'"))


def test_rule_144_rule_ids_match_lexcore():
    """The pack's rule ids are lexcore's (the Lean proof `decision_eq` checks the findings too)."""
    lean = (export.TEMPLATES / "Lexcore/US/CFR17/Rule144Conditions.lean").read_text()
    lex_ids = re.findall(r'^\s+id := "(us\.144\.[^"]+)"', lean, flags=re.M)
    pack_ids = [r["id"] for r in yaml.safe_load((PACKS / "us-rule-144/rules/144.yaml").read_text())]
    assert lex_ids == pack_ids


@pytest.fixture(scope="module")
def bridged_projects(tmp_path_factory) -> dict[str, Path]:
    if not _have_lake():
        pytest.skip("lake (Lean 4) not installed")
    base = tmp_path_factory.mktemp("bridged")
    out = {}
    for name in BRIDGED:
        res = export.export_pack(PACKS / name, base / name)
        # The bridge only (the pack's own Checks are covered elsewhere and are slow for the FPO).
        export.build(res.out_dir, "CarveoutPack.LexcoreBridge")
        out[name] = res.out_dir
    return out


@needs_lake
@pytest.mark.parametrize("name", sorted(BRIDGED))
def test_bridge_builds_with_standard_axioms(bridged_projects, name):
    project = bridged_projects[name]
    audit = (project / "CarveoutPack/Audit.lean").read_text().splitlines()
    lines = ["import CarveoutPack.LexcoreBridge"]
    lines += [ln for ln in audit if ln.startswith("#print axioms CarveoutPack.LexcoreBridge.")]
    (project / "BridgeAudit.lean").write_text("\n".join(lines) + "\n")
    proc, _ = export.run_lake(project, "env", "lean", "BridgeAudit.lean")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    bridge = {}
    for line in proc.stdout.splitlines():
        m = re.match(r"'(CarveoutPack\.LexcoreBridge\.[^']+)' depends on axioms: \[(.*)\]", line)
        if m:
            bridge[m.group(1)] = {a.strip() for a in m.group(2).split(",")}
    assert "CarveoutPack.LexcoreBridge.agrees" in bridge
    for thm, axs in bridge.items():
        assert axs <= STD_AXIOMS, (thm, axs)


def _scenarios(name: str) -> list[dict]:
    out = []
    for f in sorted((PACKS / name / "scenarios").glob("*.yaml")):
        out += yaml.safe_load(f.read_text())
    return out


@needs_lake
@pytest.mark.parametrize("name", sorted(BRIDGED))
def test_certificates_prove_the_lexcore_verdict(bridged_projects, name):
    """Every certificate of a bridged pack also proves lexcore's verdict on its input (in scope),
    which is the pack's own verdict without the approval gate."""
    cases = [s for s in _scenarios(name) if s.get("require_approved") is False and "expect" in s]
    seen = set()
    for i, s in enumerate(cases):
        verdict = s["expect"]["verdict"]
        res = certify.certify(
            PACKS / name,
            {"facts": s["facts"]},
            {"verdict": verdict},
            project=bridged_projects[name],
            name=f"bridge_{i}",
            require_approved=False,
        )
        assert res.passed, res.output
        if res.lexcore_verdict is None:  # scope not met or unknown: the bridge claims nothing
            assert verdict in ("not_applicable", "escalate")
            assert "theorem lexcore_agrees" not in Path(res.cert_file).read_text()
            continue
        assert res.lexcore_verdict == verdict
        assert "theorem lexcore_agrees" in Path(res.cert_file).read_text()
        assert "'CarveoutCert.lexcore_agrees'" in res.output
        seen.add(verdict)
    assert len(seen) >= 2, seen


@needs_lake
def test_out_of_scope_certificate_claims_nothing_about_lexcore(bridged_projects):
    res = certify.certify(
        PACKS / "uk-financial-promotion",
        {"comm.subject_matter": "claims_management"},
        "not_applicable",
        project=bridged_projects["uk-financial-promotion"],
        name="bridge_out_of_scope",
    )
    assert res.passed, res.output
    assert res.lexcore_verdict is None
    assert "the bridge claims nothing here" in Path(res.cert_file).read_text()


@needs_lake
def test_a_pack_that_drifts_from_lexcore_fails_to_build(tmp_path):
    """Change the pack's reading of Rule 144(h) (5,000 -> 4,000 units): it no longer agrees with
    lexcore's, and the bridge (so every certificate of the pack) stops building."""
    pack = tmp_path / "us-rule-144"
    shutil.copytree(PACKS / "us-rule-144", pack)
    rules = pack / "rules" / "144.yaml"
    text, old = rules.read_text(), "{gt: [form144.units_3m, 5000]}"
    assert old in text
    rules.write_text(text.replace(old, "{gt: [form144.units_3m, 4000]}"))
    res = export.export_pack(pack, tmp_path / "project", ROOT / "vendor" / "lexcore" / "corpus")
    with pytest.raises(RuntimeError, match="lake build failed"):
        export.build(res.out_dir, "CarveoutPack.LexcoreBridge")
