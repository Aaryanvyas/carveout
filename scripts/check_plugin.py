"""Check the Claude Code / Codex plugin files without any third-party package.

    python3 scripts/check_plugin.py

Checks that the manifests parse and agree, that the MCP server entry runs `carveout mcp`, that
every skill has a SKILL.md with a `name` matching its folder and a `description`, and that every
command has a description. `claude plugin validate .` is the full check; this one runs in CI
without the claude CLI.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXPECTED_SKILLS = {"carveout-check", "carveout-explain", "carveout-certify"}
errors: list[str] = []


def load(rel: str) -> dict:
    try:
        return json.loads((ROOT / rel).read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        errors.append(f"{rel}: {e}")
        return {}


def frontmatter(rel: str) -> tuple[dict[str, str], str]:
    text = (ROOT / rel).read_text(encoding="utf-8")
    m = re.match(r"---\n(.*?)\n---\n(.*)", text, re.S)
    if not m:
        errors.append(f"{rel}: no YAML frontmatter")
        return {}, ""
    fields = {}
    for line in m.group(1).splitlines():
        key, sep, value = line.partition(":")
        if sep and not line.startswith(" "):
            fields[key.strip()] = value.strip()
    return fields, m.group(2)


plugin = load(".claude-plugin/plugin.json")
market = load(".claude-plugin/marketplace.json")
mcp = load(".mcp.json")

name = plugin.get("name")
if name != "carveout":
    errors.append(f"plugin.json: name is {name!r}, expected 'carveout'")
if market.get("name") != "carveout":
    errors.append("marketplace.json: the marketplace must be named 'carveout' (carveout@carveout)")
for field in ("owner", "plugins"):
    if field not in market:
        errors.append(f"marketplace.json: missing {field}")
entries = [p for p in market.get("plugins", []) if p.get("name") == name]
if len(entries) != 1:
    errors.append(f"marketplace.json: expected one entry named {name!r}")
elif entries[0].get("source") not in ("./", "."):
    errors.append('marketplace.json: the carveout entry\'s source should be the repository, "./"')

server = mcp.get("mcpServers", {}).get("carveout")
if not server:
    errors.append(".mcp.json: no mcpServers.carveout entry")
else:
    line = " ".join([server.get("command", ""), *server.get("args", [])])
    if 'carveout}" mcp' not in line and "carveout mcp" not in line:
        errors.append(".mcp.json: the carveout server does not run `carveout mcp`")
    if "CLAUDE_PLUGIN_ROOT" in line:
        errors.append(".mcp.json: Codex does not expand ${CLAUDE_PLUGIN_ROOT}; keep checks inline")

skills_dir = ROOT / "skills"
found = {p.name for p in skills_dir.iterdir() if p.is_dir()} if skills_dir.is_dir() else set()
for missing in sorted(EXPECTED_SKILLS - found):
    errors.append(f"skills/{missing}/SKILL.md is missing")
for skill in sorted(found):
    rel = f"skills/{skill}/SKILL.md"
    if not (ROOT / rel).is_file():
        errors.append(f"{rel} is missing")
        continue
    fields, body = frontmatter(rel)
    if fields.get("name") != skill:
        errors.append(f"{rel}: name {fields.get('name')!r} does not match its folder")
    if not fields.get("description"):
        errors.append(f"{rel}: no description")
    if not re.search(r"no\s+legal\s+review", body):
        errors.append(f"{rel}: must say the rules are drafts with no legal review")
    if len(body.splitlines()) > 150:
        errors.append(f"{rel}: over 150 lines; link to the docs instead of copying them")

commands_dir = ROOT / "commands"
for cmd in sorted(commands_dir.glob("*.md")) if commands_dir.is_dir() else []:
    if not frontmatter(f"commands/{cmd.name}")[0].get("description"):
        errors.append(f"commands/{cmd.name}: no description")

if errors:
    print("\n".join("FAIL " + e for e in errors))
    sys.exit(1)
print(f"ok   plugin {name}: {len(found)} skills, manifests and .mcp.json parse")
