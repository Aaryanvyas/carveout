"""``carveout demo``: the guided tour (:mod:`carveout.tour`) as real runs in the terminal."""

from __future__ import annotations

import textwrap
from typing import Any

import typer

from .dsl import load_pack, resolve_pack
from .engine import check
from .model import Pack
from .tour import STEPS, Step

EXIT = {"compliant": 0, "violation": 3, "escalate": 4, "not_applicable": 5}
COLOUR = {"violation": "red", "escalate": "yellow", "compliant": "green", "not_applicable": "white"}
SOURCES = {
    "ecfr": "eCFR",
    "eurlex": "EUR-Lex",
    "legislation-uk": "legislation.gov.uk",
    "fca": "FCA Handbook",
    "uscode": "US Code",
}
CAVEAT = (
    "Draft rules, no legal review: every rule is status: draft and no lawyer has reviewed them. "
    "The demo uses --no-require-approved so draft rules can decide; by default carveout "
    "escalates. Do not rely on any verdict for a real decision."
)

_packs: dict[str, Pack] = {}


def _pack(pid: str) -> Pack:
    if pid not in _packs:
        _packs[pid] = load_pack(resolve_pack(pid))
    return _packs[pid]


def run_step(s: Step) -> dict[str, Any]:
    d = check(_pack(s.pack), s.facts(), require_approved=s.require_approved)
    return d.to_record()


def _w(text: str, indent: str = "   ") -> str:
    return textwrap.fill(
        text, width=96, initial_indent=indent, subsequent_indent=indent, break_on_hyphens=False
    )


def _echo(text: str = "", **style: Any) -> None:
    typer.secho(text, **style) if style else typer.echo(text)


def _verdict_line(rec: dict[str, Any]) -> None:
    v = rec["verdict"]
    typer.echo("   verdict: ", nl=False)
    typer.secho(v.upper(), fg=COLOUR[v], bold=True, nl=False)
    typer.echo(f"   (exit code {EXIT[v]})")


def _short(items: list[str], n: int = 4) -> str:
    return ", ".join(items[:n]) + (f" and {len(items) - n} more" if len(items) > n else "")


def _provision(pack: Pack, pid: str) -> None:
    prov = pack.corpus_index.get(pid) if pack.corpus_index is not None else None
    if prov is None:
        return
    src = SOURCES.get(pid.split(":", 1)[0], pid.split(":", 1)[0])
    _echo(f"   {pid}", fg="cyan")
    _echo(f"     {prov.heading}  [{src}, {prov.licence}, as of {prov.as_of}]")
    _echo(f"     sha256 {prov.sha256}")
    if prov.store_text and prov.text:
        _echo(_w(f"“{prov.text.strip()}”", "     "))


def _changes(s: Step) -> str:
    bits = [f"drop {k}" for k in s.drop] + [f"set {k}: {v}" for k, v in s.set.items()]
    if s.require_approved:
        bits.append("default --require-approved")
    return "; ".join(bits)


def demo(*, certify: bool | None, as_json: bool) -> int:
    results = [(s, run_step(s)) for s in STEPS]
    ok = all(rec["verdict"] == s.expect for s, rec in results)
    first = results[0][1]
    again = run_step(STEPS[0])
    same_id = again["decision_id"] == first["decision_id"]
    if as_json:
        lean = _certify(certify, quiet=True)
        out = {
            "ok": ok and same_id and lean.get("passed", True) is not False,
            "caveat": CAVEAT,
            "steps": [
                {
                    "id": s.id,
                    "title": s.title,
                    "pack": s.pack,
                    "expect": s.expect,
                    "verdict": rec["verdict"],
                    "decision_id": rec["decision_id"],
                    "findings": rec["findings"],
                    "reasons": rec["reasons"],
                    "sub_decisions": rec["sub_decisions"],
                }
                for s, rec in results
            ],
            "deterministic_decision_id": same_id,
            "lean": lean,
        }
        typer.echo(__import__("json").dumps(out, indent=2, ensure_ascii=False))
        return 0 if out["ok"] else 1

    _echo("carveout demo", bold=True, nl=False)
    _echo(": a tour of bundled packs, offline. Every result below is a real run.")
    _echo(_w(CAVEAT, "  "), fg="yellow")
    for i, (s, rec) in enumerate(results, 1):
        pack = _pack(s.pack)
        _echo()
        _echo(f"{i}. {s.title}", bold=True, nl=False)
        _echo(f"   [{s.pack}]", fg="bright_black")
        _echo(_w(s.story))
        if i > 1 and s.facts_file == STEPS[0].facts_file:
            _echo(f"   change from step 1: {_changes(s)}", fg="bright_black")
        _verdict_line(rec)
        for f in rec["findings"]:
            title = next((r.title for r in pack.rules if r.id == f["rule"]), "")
            _echo(f"   [{f['kind']}] {f['rule']} ({f['rule_status']})")
            _echo(_w(title, "      "))
            if f["unknown_facts"]:
                _echo(_w(f"unknown facts: {_short(f['unknown_facts'], 3)}", "      "), fg="yellow")
            if f["marked_exceptions"]:
                _echo(
                    _w(
                        f"marked (unencoded) carve-outs: {_short(f['marked_exceptions'], 3)}",
                        "      ",
                    ),
                    fg="yellow",
                )
            if f["escalated_packs"]:
                _echo(f"      delegated packs that escalated: {', '.join(f['escalated_packs'])}")
        for sid, sd in rec["sub_decisions"].items() if rec["verdict"] != "not_applicable" else ():
            _echo(f"   delegated to {sid}: {sd['verdict']} (decision_id {sd['decision_id'][:16]}…)")
        if rec["verdict"] in ("escalate", "not_applicable") and not rec["findings"]:
            _echo(f"   reason: {rec['reasons'][0]}" if rec["reasons"] else "")
        if i == 1:
            cites = [c["id"] for f in rec["findings"] for c in f["cites"]]
            _echo(f"   cites {len(cites)} provisions, each pinned by the sha256 of its text:")
            for pid in cites[:2]:
                _provision(pack, pid)
            _echo(f"   decision_id: {rec['decision_id']}")
        elif s.cite:
            _provision(pack, s.cite)
        _echo(_w("why: " + s.why), fg="bright_black")
        if rec["verdict"] != s.expect:
            _echo(f"   UNEXPECTED: the tour expects {s.expect}", fg="red", bold=True)

    _echo()
    _echo("Same input, same decision_id", bold=True)
    _echo(
        _w(
            "decision_id is the sha256 of the canonical decision record, without decided_at. "
            "step 1 again gives:"
        )
    )
    mark = "identical" if same_id else "DIFFERENT (bug)"
    _echo(f"   {again['decision_id']}  ({mark})", fg="green" if same_id else "red")

    _echo()
    _echo("Lean 4: the kernel checks the decision", bold=True)
    lean = _certify(certify, quiet=False)
    if lean["state"] == "passed":
        _echo(
            _w(
                f"carveout certify exported {STEPS[0].pack} to Lean and the kernel proved that the "
                f"pack's semantics give '{first['verdict']}' on step 1's facts."
            )
        )
        _echo(f"   certificate: PASSED  sha256 {lean['cert_sha256']}", fg="green")
        _echo(f"   kernel check {lean['wall_s']}s, build {lean['build_s']}s")
    elif lean["state"] == "failed":
        _echo(f"   certificate: FAILED: {lean.get('error', '')}", fg="red")
    elif lean["state"] == "skipped":
        _echo("   Lean is installed. Run `carveout demo --certify` to prove step 1 in Lean.")
    else:
        _echo(
            _w(
                "Lean is not installed, so this step is skipped. Install elan "
                "(curl https://elan.lean-lang.org/elan-init.sh -sSf | sh) and run "
                "`carveout demo --certify`, or `carveout certify <pack> --facts facts.yaml`."
            )
        )

    _echo()
    _echo("Try next", bold=True)
    for cmd, note in [
        ("carveout demo --show-facts > promo.yaml", "the facts behind step 1"),
        (
            "carveout check uk-financial-promotion -f promo.yaml --no-require-approved",
            "edit a fact, run again",
        ),
        (
            "carveout explain uk-financial-promotion uk.fsma.s21.financial_promotion_restriction",
            "",
        ),
        ("carveout report eu-mica-crypto", "carve-out coverage"),
        ("carveout ui", "the web UI"),
        ("carveout guide", "usage for coding agents (--json too)"),
        ("carveout mcp", "the read-only MCP server"),
    ]:
        _echo(f"   $ {cmd}", nl=False)
        _echo(f"   # {note}" if note else "", fg="bright_black")
    _echo(
        _w(
            "A `carveout facts <pack>` command that prints a fill-in template is coming "
            "(https://github.com/esploro-group/carveout/issues/1). Until then, start from a "
            "scenario in packs/<pack>/scenarios/ or from `carveout demo --show-facts`."
        ),
        fg="bright_black",
    )
    return 0 if ok and same_id and lean["state"] != "failed" else 1


def _certify(certify: bool | None, quiet: bool) -> dict[str, Any]:
    """Certify step 1 in Lean. ``certify``: True = run it, False = skip, None = run if Lean is
    installed."""
    from .lean import export

    try:
        export.lake_bin()
    except FileNotFoundError:
        return {"state": "unavailable"}
    if certify is False:
        return {"state": "skipped"}
    from .engine import effective_statuses
    from .lean import certify as lean_certify

    s = STEPS[0]
    pack = _pack(s.pack)
    d = check(pack, s.facts(), require_approved=s.require_approved)
    if not quiet:
        typer.echo("   (certifying step 1; the first build of a pack takes a little longer)")
    try:
        res = lean_certify.certify(
            pack.path,
            s.facts(),
            {
                "verdict": d.verdict.value,
                "findings": [{"rule": f.rule, "kind": f.kind} for f in d.findings],
                "unapproved_rules": list(d.unapproved_rules),
            },
            require_approved=s.require_approved,
            status_overrides=effective_statuses(pack),
        )
    except Exception as e:  # report, don't crash the demo
        return {"state": "failed", "passed": False, "error": str(e)}
    return {
        "state": "passed" if res.passed else "failed",
        "passed": res.passed,
        "cert_sha256": res.cert_sha256,
        "wall_s": res.wall_s,
        "build_s": res.build_s,
        **({} if res.passed else {"error": res.output[-500:]}),
    }
