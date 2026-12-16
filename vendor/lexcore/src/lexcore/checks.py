"""Structural checks on the Lean sources, without a Lean toolchain (``lexcore check-imports``).

1. Every ``.lean`` file under ``Lexcore/`` is reachable by ``import`` from ``Lexcore.lean``. A
   module nothing imports is never built by ``lake build`` and never axiom-audited. (Batteries'
   ``mk_all --check`` does this, but lexcore has no Batteries dependency.)
2. Every generated corpus module (``Lexcore/Corpus/<Source>/<Doc>.lean``) has its header: a
   module docstring naming the document, its version date and content digest, and, for each
   provision, a ``sha256`` and a source ``url``. Without them the pin to source text is lost.
"""

from __future__ import annotations

import re
from pathlib import Path

HEX64 = r"[0-9a-f]{64}"
# Modules deliberately outside the import tree, each with the reason. Keep this short.
NOT_IMPORTED = {
    "Lexcore/Audit.lean": "#print axioms report; CI builds it alone (lake build Lexcore.Audit)",
}


def _module_of(root: Path, path: Path) -> str:
    return ".".join(path.relative_to(root).with_suffix("").parts)


def _imports(path: Path) -> list[str]:
    text = re.sub(r"/-.*?-/", "", path.read_text(encoding="utf-8"), flags=re.S)
    return re.findall(r"^\s*import\s+([\w.«»']+)", text, flags=re.M)


def unimported(root: Path) -> list[str]:
    """Lean files under ``Lexcore/`` that ``Lexcore.lean`` does not reach, as relative paths."""
    files = {_module_of(root, p): p for p in (root / "Lexcore").rglob("*.lean")}
    seen: set[str] = set()
    todo = ["Lexcore"]
    files["Lexcore"] = root / "Lexcore.lean"
    while todo:
        mod = todo.pop()
        if mod in seen or mod not in files:
            continue
        seen.add(mod)
        todo.extend(_imports(files[mod]))
    rels = (p.relative_to(root).as_posix() for m, p in files.items() if m not in seen)
    return sorted(r for r in rels if r not in NOT_IMPORTED)


def corpus_header_errors(path: Path, rel: str) -> list[str]:
    text = path.read_text(encoding="utf-8")
    errs = []
    head = re.search(r"/-!(.*?)-/", text, flags=re.S)
    if not head:
        return [f"{rel}: no module docstring (/-! ... -/) with the document's citation"]
    h = head.group(1)
    if not re.search(r"^# \S+: \S", h, flags=re.M):
        errs.append(f"{rel}: module docstring has no citation heading ('# <source>: <doc>')")
    if not re.search(r"as of \(version at source\): \S", h):
        errs.append(f"{rel}: module docstring has no version date ('as of (version at source)')")
    if not re.search(rf"content digest `{HEX64}`", h):
        errs.append(f"{rel}: module docstring has no content digest hash")
    defs = re.findall(r"^def (\S+) : Provision where\n((?:  .*\n?)+)", text, flags=re.M)
    if not defs:
        errs.append(f"{rel}: defines no Provision")
    for name, body in defs:
        if not re.search(rf'^  sha256 := "{HEX64}"$', body, flags=re.M):
            errs.append(f"{rel}: provision {name} has no sha256 hash")
        if not re.search(r'^  url := "https?://', body, flags=re.M):
            errs.append(f"{rel}: provision {name} has no source url")
    return errs


def check(root: Path) -> list[str]:
    errs = [
        f"{f}: not imported from Lexcore.lean (never built or audited)" for f in unimported(root)
    ]
    for p in sorted((root / "Lexcore" / "Corpus").glob("*/*.lean")):
        errs += corpus_header_errors(p, p.relative_to(root).as_posix())
    return errs
