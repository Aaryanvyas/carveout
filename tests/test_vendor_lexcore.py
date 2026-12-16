"""The vendored lexcore snapshot (vendor/lexcore) is exactly what scripts/sync_lexcore.py wrote."""

import importlib.util
import json
import re
import shutil
from pathlib import Path

import yaml

import lexcore
from lexcore.verify import verify

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "lexcore"

spec = importlib.util.spec_from_file_location("sync_lexcore", ROOT / "scripts/sync_lexcore.py")
sync_lexcore = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sync_lexcore)


def test_checksums_cover_the_snapshot():
    assert sync_lexcore.check(VENDOR) == [], "vendor/lexcore was edited: re-run sync_lexcore.py"


def test_commit_is_recorded():
    commit = (VENDOR / "LEXCORE_COMMIT").read_text().strip()
    assert re.fullmatch(r"[0-9a-f]{40}", commit), commit  # a clean commit, not "-dirty"


def test_docs_name_the_vendored_commit():
    """README.md and docs/lexcore.md say exactly which lexcore commit is vendored."""
    commit = (VENDOR / "LEXCORE_COMMIT").read_text().strip()
    for doc in ("README.md", "docs/lexcore.md"):
        text = (ROOT / doc).read_text()
        named = set(re.findall(r"[Vv]endored lexcore commit:\W*`([0-9a-f]{40})`", text))
        assert named == {commit}, f"{doc} names {named}, vendor/lexcore is {commit}"


def test_no_shipped_pack_reads_tests():
    for pack in sorted((ROOT / "packs").glob("*/pack.yaml")):
        head = yaml.safe_load(pack.read_text())
        for root in head.get("corpus_roots") or []:
            resolved = (pack.parent / root).resolve()
            assert not resolved.is_relative_to(ROOT / "tests"), (pack, root)


def test_vendored_lean_library_has_the_bridged_formalisations():
    for module in (
        "US/CFR17/Rule144Conditions",
        "US/CFR17/Rule144",
        "UK/FSMA/S21",
        "UK/FPO/Investors",
    ):
        assert (VENDOR / "Lexcore" / f"{module}.lean").is_file()


def test_dirty_commit_is_rejected(tmp_path):
    copy = tmp_path / "lexcore"
    shutil.copytree(VENDOR, copy, ignore=shutil.ignore_patterns("__pycache__"))
    (copy / "LEXCORE_COMMIT").write_text("abc-dirty\n")
    (copy / "CHECKSUMS").write_text(sync_lexcore.checksums(copy))
    assert any("LEXCORE_COMMIT" in e for e in sync_lexcore.check(copy))


def test_tampering_is_detected(tmp_path):
    copy = tmp_path / "lexcore"
    shutil.copytree(VENDOR, copy, ignore=shutil.ignore_patterns("__pycache__"))
    f = copy / "Lexcore" / "Core.lean"
    f.write_text(f.read_text() + "\n-- edited\n")
    (copy / "extra.txt").write_text("x")
    errs = sync_lexcore.check(copy)
    assert any("Core.lean: sha256 differs" in e for e in errs)
    assert any("extra.txt: not in CHECKSUMS" in e for e in errs)


def test_carveout_uses_the_vendored_package_and_corpus():
    assert Path(lexcore.__file__).resolve().is_relative_to(VENDOR.resolve())
    manifest = json.loads((VENDOR / "corpus" / "MANIFEST.json").read_text())
    assert manifest["schema"] == "lexcore-corpus-manifest/1"
    assert verify(VENDOR / "corpus").ok
    assert not (ROOT / "corpus").exists()
    assert not (ROOT / "src" / "carveout" / "lean" / "templates").exists()
