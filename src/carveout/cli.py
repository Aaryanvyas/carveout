"""Command line: ``carveout lint|check|explain|report|packs|ingest|export-lean|certify|mcp``.

``carveout check`` exit codes (only ``compliant`` exits 0, so a script can never mistake any
other answer for a pass): 0 compliant, 3 violation, 4 escalate, 5 not_applicable, 1 pack or input
error, 2 usage error.

``carveout export-lean`` and ``carveout certify`` need Lean 4 (``lake`` on PATH or in
~/.elan/bin) only for ``--build`` and for certifying; ``certify`` exits 0 only when the kernel
checks the certificate (and the certificates of every delegated pack).
"""

from __future__ import annotations

import json
import sys
import textwrap
from pathlib import Path
from typing import Annotated, Any

import typer
import yaml

from .dsl import PackError, list_packs, load_pack, resolve_pack
from .engine import InputError, PackInvalid, check
from .lint import explain_rule, lint_pack, pack_report
from .model import Pack, Verdict

app = typer.Typer(
    add_completion=False,
    no_args_is_help=True,
    help="Fail-closed checks of proposed actions against encoded regulation.",
)

EXIT_CODES = {
    Verdict.COMPLIANT: 0,
    Verdict.VIOLATION: 3,
    Verdict.ESCALATE: 4,
    Verdict.NOT_APPLICABLE: 5,
}

PackArg = Annotated[str, typer.Argument(help="Pack id (looked up under packs/) or directory")]
CorpusOpt = Annotated[
    list[Path] | None,
    typer.Option("--corpus", help="Extra corpus root searched first (repeatable)"),
]
JsonOpt = Annotated[bool, typer.Option("--json", help="Machine-readable JSON output")]


def _fail(msg: str, code: int = 1) -> typer.Exit:
    typer.echo(msg, err=True)
    return typer.Exit(code)


def _load(pack: str, corpus: list[Path] | None) -> Pack:
    try:
        return load_pack(resolve_pack(pack), corpus_roots=corpus or [])
    except PackError as e:
        raise _fail(f"error: {e}") from e


def _dump(obj: Any) -> None:
    typer.echo(json.dumps(obj, indent=2, ensure_ascii=False))


@app.command()
def lint(
    pack: PackArg,
    corpus: CorpusOpt = None,
    as_json: JsonOpt = False,
    scenarios: Annotated[bool, typer.Option(help="Run scenario files (lint 5)")] = True,
) -> None:
    """Lint a pack (L1 markers, L2 citations/facts, L3 hashes, L4 exceptions, L5 scenarios)."""
    p = _load(pack, corpus)
    issues = lint_pack(p, scenarios=scenarios)
    errors = [i for i in issues if i.severity == "error"]
    if as_json:
        _dump({"pack": p.pack, "ok": not errors, "issues": [i.to_dict() for i in issues]})
    else:
        for i in issues:
            typer.echo(str(i))
        n_sc = len(p.scenarios) if scenarios else 0
        typer.echo(
            f"{p.pack}: {len(p.rules)} rules, {n_sc} scenarios checked, "
            f"{len(errors)} error(s)" + ("" if errors else " - OK")
        )
    raise typer.Exit(1 if errors else 0)


def _read_facts(path: Path) -> dict[str, Any]:
    try:
        text = sys.stdin.read() if str(path) == "-" else path.read_text(encoding="utf-8")
        data = yaml.safe_load(text)
    except (OSError, yaml.YAMLError) as e:
        raise _fail(f"error: cannot read facts from {path}: {e}") from e
    if data is None:
        return {}
    if not isinstance(data, dict):
        raise _fail(f"error: facts file {path} must be a mapping of fact name to value")
    return data


@app.command("check")
def check_cmd(
    pack: PackArg,
    facts: Annotated[
        Path, typer.Option("--facts", "-f", help="YAML/JSON facts file ('-' = stdin)")
    ],
    require_approved: Annotated[
        bool,
        typer.Option(
            "--require-approved/--no-require-approved",
            help="Only approved rules can support a verdict other than escalate (default on)",
        ),
    ] = True,
    corpus: CorpusOpt = None,
    as_json: JsonOpt = False,
) -> None:
    """Decide a proposed action. Exit 0 only for compliant."""
    p = _load(pack, corpus)
    raw = _read_facts(facts)
    try:
        d = check(p, raw, require_approved=require_approved)
    except PackInvalid as e:
        raise _fail(f"error: {e}") from e
    except InputError as e:
        raise _fail(f"error: invalid facts: {e}") from e
    if as_json:
        _dump(d.to_record())
    else:
        typer.echo(f"verdict: {d.verdict.value.upper()}")
        typer.echo(f"pack: {d.pack} {d.pack_version} (digest {d.pack_digest[:16]})")
        typer.echo(f"decision_id: {d.decision_id}")
        if not require_approved:
            typer.echo("note: --no-require-approved: draft/reviewed rules counted as approved")
        for f in d.findings:
            cites = ", ".join(c.id for c in f.cites)
            typer.echo(f"  [{f.kind}] {f.rule} ({f.rule_status}) cites {cites}")
            if f.unknown_facts:
                typer.echo(f"      unknown facts: {', '.join(f.unknown_facts)}")
            if f.marked_exceptions:
                typer.echo(f"      unencoded (marked) exceptions: {', '.join(f.marked_exceptions)}")
            if f.escalated_packs:
                typer.echo(f"      delegated packs that escalated: {', '.join(f.escalated_packs)}")
        for sid, sd in d.sub_decisions.items():
            typer.echo(
                f"  delegated: {sid} {sd.pack_version} -> {sd.verdict.value} "
                f"(decision_id {sd.decision_id})"
            )
        for r in d.reasons:
            typer.echo(f"  - {r}")
    raise typer.Exit(EXIT_CODES[d.verdict])


@app.command()
def explain(
    pack: PackArg, rule_id: str, corpus: CorpusOpt = None, as_json: JsonOpt = False
) -> None:
    """Show a rule with its cited provisions, conditions and exceptions."""
    p = _load(pack, corpus)
    try:
        info = explain_rule(p, rule_id)
    except KeyError as e:
        raise _fail(f"error: {e.args[0]}") from e
    if as_json:
        _dump(info)
        return
    w = textwrap.TextWrapper(width=96, initial_indent="      ", subsequent_indent="      ")
    typer.echo(f"{info['rule']}: {info['title']}")
    typer.echo(
        f"  status: {info['status']} (effective: {info['effective_status']})   file: {info['file']}"
    )
    if info["notes"]:
        typer.echo("  notes:")
        typer.echo(w.fill(info["notes"]))
    for c in info["cites"]:
        if not c["resolved"]:
            typer.echo(f"  cites {c['id']}: UNRESOLVED")
            continue
        typer.echo(
            f"  cites {c['id']} - {c['heading']} [{c['kind']}, {c['licence']}, as of {c['as_of']}]"
        )
        typer.echo(f"      sha256 {c['sha256']}")
        if c["text"]:
            typer.echo(w.fill(c["text"]))
        for m in c["markers"]:
            typer.echo(f"      marker {m['ref']} ({m['kind']}): {m['text']!r}")
    typer.echo(f"  applies:  {info['applies']}")
    typer.echo(f"  violated: {info['violated']}")
    if not info["exceptions"]:
        typer.echo("  exceptions: none")
    for ex in info["exceptions"]:
        typer.echo(f"  exception {ex['id']} [{ex['status']}] handles {ex['handles'] or '-'}")
        if ex["when"]:
            typer.echo(f"      when: {ex['when']}")
        if ex["reason"]:
            typer.echo(w.fill("reason: " + ex["reason"]))
    typer.echo(f"  {info['semantics']}")


@app.command()
def report(
    pack: PackArg,
    corpus: CorpusOpt = None,
    as_json: JsonOpt = False,
    scenarios: Annotated[bool, typer.Option(help="Run scenario files")] = True,
) -> None:
    """Coverage report: rules by status, exceptions by status with reasons, unhandled markers."""
    p = _load(pack, corpus)
    rep = pack_report(p, run_scenarios=scenarios)
    if as_json:
        _dump(rep)
        return
    w = textwrap.TextWrapper(width=96, initial_indent="        ", subsequent_indent="        ")
    typer.echo(f"{rep['pack']} {rep['version']} - {rep['title']}")
    typer.echo(f"  digest {rep['pack_digest']}")
    c = rep["corpus"]
    typer.echo(
        f"  corpus: {len(c['docs'])} doc(s) loaded, licences {c['licences']}"
        + (f", MISSING {c['missing_docs']}" if c["missing_docs"] else "")
    )
    r = rep["rules"]
    typer.echo(f"Rules: {r['total']}")
    for st in ("draft", "reviewed", "approved"):
        eff = len(r["by_effective_status"][st])
        typer.echo(f"  {st:9s} {len(r['by_status'][st]):3d}   (effective {eff})")
    ex = rep["exceptions"]
    typer.echo(f"Exceptions: {sum(len(v) for v in ex.values())}")
    for st in ("encoded", "marked", "excluded"):
        typer.echo(f"  {st:9s} {len(ex[st]):3d}")
        for e in ex[st]:
            typer.echo(f"    - {e['rule']}#{e['id']}  handles {e['handles'] or '-'}")
            if e["when"]:
                typer.echo(f"        when: {e['when']}")
            if e["reason"]:
                typer.echo(w.fill("reason: " + e["reason"]))
    typer.echo(
        f"Exception markers in cited provisions: {len(rep['markers'])}, "
        f"unhandled: {len(rep['unhandled_markers'])}"
    )
    for m in rep["unhandled_markers"]:
        typer.echo(f"  - {m['rule']}: {m['marker']} ({m['kind']}) {m['text']!r}")
    if rep["scenarios"] is not None:
        s = rep["scenarios"]
        typer.echo(f"Scenarios: {s['total']}, failing: {s['failing']}")
    errs = [i for i in rep["lint"] if i["severity"] == "error"]
    typer.echo(f"Lint: {len(errs)} error(s)")
    for i in errs:
        loc = ": ".join(x for x in (i["file"], i["rule_id"]) if x)
        typer.echo(f"  {loc}: [{i['code']}] {i['message']}")


@app.command()
def packs(as_json: JsonOpt = False) -> None:
    """List the packs found in the pack search path."""
    found = list_packs()
    if as_json:
        _dump([{"id": d.name, "path": str(d)} for d in found])
        return
    for d in found:
        typer.echo(f"{d.name}\t{d}")


@app.command(
    context_settings={"allow_extra_args": True, "ignore_unknown_options": True},
)
def ingest(ctx: typer.Context) -> None:
    """Ingest a regulatory document into the corpus (needs the `ingest` extra).

    Arguments are passed through:
    `carveout ingest <source> <doc> [--as-of YYYY-MM-DD] [--corpus DIR]`.
    """
    try:
        from carveout.ingest.__main__ import main as ingest_main
    except ImportError as exc:  # httpx / lxml missing
        msg = f"ingestion needs the 'ingest' extra: pip install 'carveout[ingest]' ({exc})"
        raise _fail(msg) from exc
    raise typer.Exit(ingest_main(list(ctx.args)))


@app.command("export-lean")
def export_lean(
    pack: PackArg,
    out: Annotated[Path, typer.Argument(help="Directory for the generated Lake project")],
    build: Annotated[bool, typer.Option("--build", help="Run `lake build` on the project")] = False,
    corpus: Annotated[
        Path | None,
        typer.Option("--corpus", help="Corpus dir (*.jsonl); default: pack.yaml corpus_roots"),
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Export a pack as a Lean 4 project (rule statuses: the engine's effective statuses)."""
    from .engine import effective_statuses
    from .lean import export, packio

    p = _load(pack, None)
    try:
        res = export.export_pack(p.path, out, corpus, status_overrides=effective_statuses(p))
    except packio.PackError as e:
        raise _fail(f"error: {e}") from e
    summary: dict[str, Any] = {
        "out_dir": str(res.out_dir),
        "pack": res.pack.id,
        "rules": len(res.pack.rules),
        "subpacks": res.pack.subpacks,
        "lint": res.lint.as_dict(),
    }
    if build:
        try:
            summary["build_s"] = round(export.build(res.out_dir), 2)
        except (RuntimeError, FileNotFoundError) as e:
            raise _fail(f"error: {e}") from e
    if as_json:
        _dump(summary)
    else:
        typer.echo(f"exported {res.pack.id} ({len(res.pack.rules)} rules) to {res.out_dir}")
        if res.pack.subpacks:
            typer.echo(f"  delegates to {', '.join(res.pack.subpacks)} (sub-verdicts are inputs)")
        if build:
            typer.echo(f"  lake build: {summary['build_s']}s")


@app.command("certify")
def certify_cmd(
    pack: PackArg,
    facts: Annotated[
        Path, typer.Option("--facts", "-f", help="YAML/JSON facts file ('-' = stdin)")
    ],
    expect: Annotated[
        str | None,
        typer.Option(
            "--expect",
            help="Expected decision (JSON file or inline JSON; a bare "
            "verdict is allowed). Default: the engine's decision",
        ),
    ] = None,
    require_approved: Annotated[
        bool, typer.Option("--require-approved/--no-require-approved")
    ] = True,
    project: Annotated[
        Path | None, typer.Option("--project", help="Lake project dir (default: a cache)")
    ] = None,
    as_json: JsonOpt = False,
) -> None:
    """Prove a decision in Lean: the kernel checks that the exported pack decides these facts
    as expected (by default, as the engine did). Exit 0 only if every certificate checks."""
    from .engine import effective_statuses
    from .lean import certify as lean_certify
    from .lean import packio

    p = _load(pack, None)
    raw = _read_facts(facts)
    try:
        d = check(p, raw, require_approved=require_approved)
    except PackInvalid as e:
        raise _fail(f"error: {e}") from e
    except InputError as e:
        raise _fail(f"error: invalid facts: {e}") from e
    exp: Any = (
        expect
        if expect is not None
        else {
            "verdict": d.verdict.value,
            "findings": [{"rule": f.rule, "kind": f.kind} for f in d.findings],
            "unapproved_rules": list(d.unapproved_rules),
        }
    )
    try:
        res = lean_certify.certify(
            p.path,
            raw,
            exp,
            project=project,
            require_approved=require_approved,
            status_overrides=effective_statuses(p),
        )
    except (packio.PackError, ValueError, KeyError, RuntimeError, FileNotFoundError) as e:
        raise _fail(f"error: {e}") from e
    out = res.as_dict()
    if res.passed:
        out.pop("output")
    out["decision_id"] = d.decision_id
    if as_json:
        _dump(out)
    else:
        typer.echo(f"certificate: {'PASSED' if res.passed else 'FAILED'} ({res.cert_file})")
        typer.echo(
            f"  expected verdict: {res.expected['verdict']} (engine: {d.verdict.value}, "
            f"decision_id {d.decision_id})"
        )
        typer.echo(f"  sha256 {res.cert_sha256}")
        for sid, sub in (res.sub_certificates or {}).items():
            typer.echo(
                f"  delegated {sid}: {'PASSED' if sub['passed'] else 'FAILED'} "
                f"({sub['cert_file']}, sha256 {sub['cert_sha256']})"
            )
        if not res.passed:
            typer.echo(res.output, err=True)
    raise typer.Exit(0 if res.passed else 1)


@app.command()
def mcp() -> None:
    """Run the read-only MCP server on stdio."""
    from .mcp_server import main as serve

    serve()


def main() -> None:  # console-script entry point
    app()


if __name__ == "__main__":
    main()
