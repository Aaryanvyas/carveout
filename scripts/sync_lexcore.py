"""Refresh the vendored lexcore snapshot in ``vendor/lexcore/``.

    uv run python scripts/sync_lexcore.py --from ../lexcore [--allow-dirty]
    uv run python scripts/sync_lexcore.py --check          # verify CHECKSUMS only

carveout takes its regulation corpus, the corpus Python package and the Lean semantics from
lexcore. Both repositories are private for now, so carveout's CI cannot fetch lexcore; it vendors a
snapshot instead. This script copies, from a lexcore checkout:

* ``src/lexcore/``  the Python package (corpus model, hashing, verification, fetchers);
* ``corpus/``       the verbatim, sha256-pinned corpus and its MANIFEST.json;
* ``Lexcore/`` and ``lean-toolchain``: the Lean library. ``carveout export-lean`` / ``certify``
  copy the core (``Core``, ``Theorems``, ``Lits``, ``Audit``) into every generated project, and
  the whole library (``Provision``, ``Observation``, the generated ``Corpus/`` and the
  formalisations such as ``US/CFR17/Rule144Conditions``) into the project of a pack with a lexcore
  bridge (``packs/<id>/lean/LexcoreBridge.lean``), which imports a lexcore formalisation and proves
  the pack agrees with it;
* ``LICENSE`` and ``NOTICE``.

It records the source commit in ``vendor/lexcore/LEXCORE_COMMIT`` and writes
``vendor/lexcore/CHECKSUMS`` (``sha256  path`` for every other file of the snapshot), which
``tests/test_vendor_lexcore.py`` verifies. Never edit the snapshot by hand: change lexcore, then
re-sync.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENDOR = ROOT / "vendor" / "lexcore"
TREES = ["src/lexcore", "corpus", "Lexcore"]
FILES = [
    "lean-toolchain",
    "LICENSE",
    "NOTICE",
]
GENERATED = ("LEXCORE_COMMIT", "CHECKSUMS", "README.md")
README = """\
# vendor/lexcore

A snapshot of [lexcore](https://github.com/esploro-group/lexcore) (private for now): the
regulation corpus, the `lexcore` Python package and the Lean library (`Lexcore/`: the core, the
generated corpus modules and the formalisations). carveout vendors it until both repositories are
public. See `docs/lexcore.md` for what carveout uses and how to bump the snapshot.

- `LEXCORE_COMMIT`: the lexcore commit this snapshot was taken from.
- `CHECKSUMS`: sha256 of every other file here; `tests/test_vendor_lexcore.py` checks it.

Do not edit these files. Change lexcore, then run
`uv run python scripts/sync_lexcore.py --from <lexcore checkout>` and commit the result.
"""


def _ignored(path: Path) -> bool:
    return "__pycache__" in path.parts or path.suffix in (".pyc", ".pyo")


def snapshot_files(vendor: Path = VENDOR) -> list[Path]:
    """Every file of the snapshot that CHECKSUMS covers (relative paths, sorted)."""
    out = []
    for p in sorted(vendor.rglob("*")):
        rel = p.relative_to(vendor)
        if p.is_file() and not _ignored(rel) and rel.as_posix() != "CHECKSUMS":
            out.append(rel)
    return out


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def checksums(vendor: Path = VENDOR) -> str:
    return "".join(f"{sha256(vendor / rel)}  {rel.as_posix()}\n" for rel in snapshot_files(vendor))


def check(vendor: Path = VENDOR) -> list[str]:
    """Differences between CHECKSUMS and the files on disk (empty if they agree)."""
    path = vendor / "CHECKSUMS"
    if not path.is_file():
        return ["CHECKSUMS is missing"]
    recorded = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        digest, _, rel = line.partition("  ")
        recorded[rel] = digest
    actual = {rel.as_posix(): sha256(vendor / rel) for rel in snapshot_files(vendor)}
    errs = [f"{rel}: not in CHECKSUMS" for rel in sorted(actual.keys() - recorded.keys())]
    errs += [f"{rel}: listed but missing" for rel in sorted(recorded.keys() - actual.keys())]
    errs += [
        f"{rel}: sha256 differs from CHECKSUMS"
        for rel in sorted(actual.keys() & recorded.keys())
        if actual[rel] != recorded[rel]
    ]
    commit_file = vendor / "LEXCORE_COMMIT"
    commit = commit_file.read_text(encoding="utf-8").strip() if commit_file.is_file() else ""
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        errs.append(f"LEXCORE_COMMIT is not a clean lexcore commit: {commit!r}")
    return errs


def git_commit(src: Path, allow_dirty: bool) -> str:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", "-C", str(src), *args], capture_output=True, text=True, check=True
        ).stdout.strip()

    commit = git("rev-parse", "HEAD")
    dirty = git("status", "--porcelain", "--", *TREES, *FILES)
    if dirty and not allow_dirty:
        raise SystemExit(f"{src} has uncommitted changes in vendored paths:\n{dirty}")
    return commit + ("-dirty" if dirty else "")


def sync(src: Path, allow_dirty: bool = False) -> str:
    src = src.resolve()
    if not (src / "src" / "lexcore" / "__init__.py").is_file():
        raise SystemExit(f"{src} is not a lexcore checkout")
    commit = git_commit(src, allow_dirty)
    if VENDOR.exists():
        shutil.rmtree(VENDOR)
    for tree in TREES:
        shutil.copytree(
            src / tree, VENDOR / tree, ignore=shutil.ignore_patterns("__pycache__", "*.pyc")
        )
    for f in FILES:
        (VENDOR / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src / f, VENDOR / f)
    (VENDOR / "README.md").write_text(README, encoding="utf-8")
    (VENDOR / "LEXCORE_COMMIT").write_text(commit + "\n", encoding="utf-8")
    (VENDOR / "CHECKSUMS").write_text(checksums(), encoding="utf-8")
    return commit


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="src", type=Path, help="a lexcore checkout")
    ap.add_argument("--allow-dirty", action="store_true", help="vendor uncommitted changes")
    ap.add_argument("--check", action="store_true", help="only verify CHECKSUMS")
    a = ap.parse_args(argv)
    if a.check or a.src is None:
        if a.src is None and not a.check:
            ap.error("give --from <lexcore checkout>, or --check")
        errs = check()
        for e in errs:
            print(f"error: {e}")
        commit = (VENDOR / "LEXCORE_COMMIT").read_text(encoding="utf-8").strip()
        ok = f"vendor/lexcore matches CHECKSUMS (lexcore {commit})"
        print(ok if not errs else "vendor/lexcore is modified")
        return 1 if errs else 0
    commit = sync(a.src, a.allow_dirty)
    n = len(snapshot_files())
    print(f"vendored lexcore {commit} into {VENDOR.relative_to(ROOT)} ({n} files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
