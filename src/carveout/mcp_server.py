"""Read-only MCP server (stdio). Tools: check_action, explain_rule, list_packs, lint_pack.

Uses the official MCP Python SDK. In SDK 2.x FastMCP is called ``MCPServer``; the decorator API is
the same. No tool writes anything: every tool is annotated read-only, non-destructive and
idempotent (``check_action`` returns a content-addressed ``decision_id``, so repeating a call with
the same inputs on the same pack yields the same id), and closed-world.
"""

from __future__ import annotations

from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import ToolAnnotations

from . import __version__
from .dsl import PackError, list_packs, load_pack, resolve_pack
from .engine import check
from .lint import explain_rule as _explain_rule
from .lint import lint_pack as _lint_pack

READ_ONLY = ToolAnnotations(
    read_only_hint=True,
    destructive_hint=False,
    idempotent_hint=True,
    open_world_hint=False,
)

server = MCPServer(
    name="carveout",
    version=__version__,
    instructions=(
        "Deterministic, fail-closed regulatory checks. check_action returns exactly one verdict: "
        "compliant, violation, escalate, or not_applicable (the pack's scope is not met; this is "
        "NOT compliant). Absent facts are unknown and lead to escalate, never to compliant. "
        "Only treat an action as cleared when verdict == 'compliant'."
    ),
)


def _load(pack: str):
    return load_pack(resolve_pack(pack))


@server.tool(title="Check a proposed action against a rule pack", annotations=READ_ONLY)
def check_action(pack: str, facts: dict[str, Any], require_approved: bool = True) -> dict[str, Any]:
    """Evaluate `facts` (fact name -> value; omit or null for unknown) against `pack`.

    Returns the full decision record: verdict, findings with citations pinned by sha256, the
    unknown facts and unencoded exceptions behind any escalation, and a content-addressed
    decision_id. Proceed only if verdict == "compliant".
    """
    p = _load(pack)
    return check(p, facts, require_approved=require_approved).to_record()


@server.tool(title="Explain a rule", annotations=READ_ONLY)
def explain_rule(pack: str, rule_id: str) -> dict[str, Any]:
    """A rule's conditions, exceptions (with status and reasons) and cited provision text."""
    return _explain_rule(_load(pack), rule_id)


@server.tool(name="list_packs", title="List rule packs", annotations=READ_ONLY)
def list_packs_tool() -> list[dict[str, Any]]:
    """Available packs with their title, version, jurisdictions and declared facts."""
    out = []
    for d in list_packs():
        try:
            p = load_pack(d)
        except PackError as e:
            out.append({"id": d.name, "error": str(e)})
            continue
        out.append(
            {
                "id": p.pack,
                "version": p.version,
                "title": p.title,
                "jurisdictions": p.jurisdictions,
                "rules": len(p.rules),
                "facts": {k: v.model_dump(exclude_none=True) for k, v in p.facts.items()},
            }
        )
    return out


@server.tool(title="Lint a rule pack", annotations=READ_ONLY)
def lint_pack(pack: str) -> dict[str, Any]:
    """Run pack lint (markers, citations, hashes, exceptions, scenarios)."""
    p = _load(pack)
    issues = _lint_pack(p)
    return {
        "pack": p.pack,
        "ok": not any(i.severity == "error" for i in issues),
        "issues": [i.to_dict() for i in issues],
    }


def main() -> None:
    server.run("stdio")


if __name__ == "__main__":
    main()
