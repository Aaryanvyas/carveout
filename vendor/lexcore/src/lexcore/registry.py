"""The registry of citations and observations, exported from Lean.

``index/registry.json`` is written by ``#export_registry`` (``Lexcore/Observation.lean``) when
``lexcore registry --export`` runs ``lake env lean scripts/ExportRegistry.lean``. It lists, per Lean
module, the provisions it pins (``@[citations]``) and its observations (``@[observation]``). It is
committed so that tools without a Lean toolchain (the drift job, ``lexcore show``) can answer
"which formalisations rest on this provision?"; CI re-exports it and fails if it is stale.

``check`` holds the registry against the corpus: every pinned hash and every observation's hash is
the provision's current hash, and every observation's quote is verbatim text of its provision
(compared after whitespace normalisation).
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from .corpus import Corpus, read_jsonl
from .hashing import normalise_text
from .ingest.manifest import load_manifest

REGISTRY = Path("index") / "registry.json"
EXPORT_SCRIPT = Path("scripts") / "ExportRegistry.lean"
KINDS = {
    "ambiguity",
    "carve-out",
    "cross-reference",
    "definition-dependency",
    "discretion",
    "temporal",
    "scope",
    "translation",
}


def load_corpus(corpus: Path) -> Corpus:
    manifest = load_manifest(corpus)
    c = Corpus()
    for entry in manifest["docs"]:
        c._add(entry["path"], read_jsonl(corpus / entry["path"]))
    return c


def load(root: Path) -> dict:
    p = root / REGISTRY
    if not p.is_file():
        return {"schema": "lexcore-registry/1", "modules": []}
    return json.loads(p.read_text(encoding="utf-8"))


def citers(root: Path) -> dict[str, list[dict]]:
    """Provision id -> [{module, what, name}] for every citation and observation resting on it."""
    out: dict[str, list[dict]] = {}
    for m in load(root).get("modules", []):
        for c in m.get("citations", []):
            out.setdefault(c["id"], []).append(
                {"module": m["module"], "what": "citation", "name": c["decl"]}
            )
        for o in m.get("observations", []):
            out.setdefault(o["provision"], []).append(
                {"module": m["module"], "what": f"observation ({o['kind']})", "name": o["id"]}
            )
    return out


def check(root: Path, corpus: Path | None = None) -> list[str]:
    corpus = corpus or root / "corpus"
    c = load_corpus(corpus)
    reg = load(root)
    errs: list[str] = []
    if reg.get("schema") != "lexcore-registry/1":
        errs.append(f"{REGISTRY}: unknown schema {reg.get('schema')!r}")
    obs_ids: dict[str, str] = {}
    for m in reg.get("modules", []):
        mod = m["module"]
        for cit in m.get("citations", []):
            p = c.get(cit["id"])
            if p is None:
                errs.append(f"{mod}: cites {cit['id']}, which is not in the corpus")
            elif not (cit["sha256"] == cit["provision_sha256"] == p.sha256):
                errs.append(f"{mod}: pin of {cit['id']} is {cit['sha256']}, corpus has {p.sha256}")
        for o in m.get("observations", []):
            where = f"{mod}: observation {o['id']}"
            if o["id"] in obs_ids:
                errs.append(f"{where}: id also used in {obs_ids[o['id']]}")
            obs_ids[o["id"]] = mod
            if o["kind"] not in KINDS:
                errs.append(f"{where}: unknown kind {o['kind']!r}")
            p = c.get(o["provision"])
            if p is None:
                errs.append(f"{where}: provision {o['provision']} is not in the corpus")
                continue
            if not (o["sha256"] == o["provision_sha256"] == p.sha256):
                errs.append(f"{where}: pinned {o['sha256']}, corpus has {p.sha256}")
            if p.store_text and normalise_text(o["quote"]) not in normalise_text(p.text):
                errs.append(f"{where}: quote is not verbatim text of {p.id}: {o['quote']!r}")
    return errs


def export(root: Path) -> subprocess.CompletedProcess:
    """Run Lean to (re)write ``index/registry.json`` (needs ``lake build`` first)."""
    lake = shutil.which("lake") or str(Path.home() / ".elan" / "bin" / "lake")
    (root / REGISTRY).parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [lake, "env", "lean", str(EXPORT_SCRIPT)], cwd=root, capture_output=True, text=True
    )
    if proc.returncode == 0:  # stable layout for review diffs: sorted keys, two-space indent
        data = json.loads((root / REGISTRY).read_text(encoding="utf-8"))
        (root / REGISTRY).write_text(
            json.dumps(data, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return proc


def render_observations(root: Path, prefix: str = "") -> str:
    """The registry's observations as text (the same layout as Lean's ``#observations``)."""
    blocks = []
    for m in load(root).get("modules", []):
        if prefix and not m["module"].startswith(prefix):
            continue
        for o in m.get("observations", []):
            lines = [
                f"[{o['kind']}] {o['id']}",
                f"  provision: {o['provision']} (sha256 {o['sha256']})",
                f'  quote: "{o["quote"]}"',
                f"  interpretation: {o['interpretation']}",
            ]
            if o.get("alternatives"):
                lines.append("  alternatives rejected:")
                for a in o["alternatives"]:
                    lines.append(f"    - {a['reading']}")
                    lines.append(f"      rejected: {a['rejected_because']}")
            lines.append(f"  effect on the model: {o['effect']}")
            if o.get("affects"):
                lines.append(f"  affects: {', '.join(o['affects'])}")
            lines.append(f"  declared: {o['decl']} ({m['module']})")
            blocks.append("\n".join(lines))
    return "\n\n".join(blocks)
