---
description: Check that carveout and its MCP server are installed and working
allowed-tools: Bash(carveout --version), Bash(command -v carveout), Bash(lake --version)
---

Check the carveout setup and report each step as ok or failed, with the fix for anything that failed:

1. Run `carveout --version`. If it fails, the fix is `uv tool install git+https://github.com/esploro-group/carveout` (needs uv and Python 3.10+), then restart the session. Stop here if it is missing.
2. Check that the carveout MCP tools are available to you (`check_action`, `explain_rule`, `list_packs`, `lint_pack`). If they are not, say so and suggest `/mcp` to see the server's status.
3. Call `list_packs` and report how many packs it returned and their ids.
4. Call `check_action` with pack `us-rule-144` and facts `{"seller.affiliate": false}`. The verdict must be `escalate` (most facts are unknown). Report the verdict and the `decision_id`.
5. Run `lake --version`. If it fails, say that Lean certificates (`carveout certify`) need elan (https://github.com/leanprover/elan); everything else works without it.

Remind the user that every bundled rule is a draft with no legal review.
