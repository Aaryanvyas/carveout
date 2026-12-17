---
name: carveout-certify
description: Produce a Lean-checked certificate for a carveout decision, so a proof checker confirms the rule pack gives that verdict on those facts. Use when asked to certify, prove, or machine-check a carveout verdict, or for an audit record of a compliance check that someone else can verify.
---

# Certify a carveout decision

`carveout certify` exports the rule pack to Lean 4 (a proof checker), and the Lean kernel checks
that the pack's rules give that verdict on those facts. The certificate proves the rules were
applied correctly; it does not prove the rules are right. Every bundled rule is a draft with no
legal review, so never call a certified decision "proven compliant" or "certified compliant".

This runs the `carveout` command in a shell; the MCP server has no certify tool.

## Steps

1. Check the setup: `carveout --version`, and `lake --version` for Lean. If Lean is missing, tell
   the user to install elan (https://github.com/leanprover/elan); it fetches the pinned toolchain on
   first use. Do not try to certify without it.
2. Write the facts to a YAML file in the user's project (for example
   `compliance/<name>.yaml`), using only fact names the pack declares (`carveout packs --json`
   lists packs; `list_packs` over MCP shows their facts). Leave unknown facts out.
3. Run the check first and keep its JSON:
   `carveout check <pack> --facts <file> --json` (add `--no-require-approved` only if the user
   asked what the draft rules say, and say so).
4. Certify with the same options:
   `carveout certify <pack> --facts <file> --json`. The first run builds the Lean project and
   can take a few minutes. Exit code 0 means every certificate checked; 1 means it failed or Lean
   is missing.
5. Report from the output: the verdict, the `decision_id`, whether the certificate passed, and
   the certificate's sha256. Packs that delegate to another pack are certified with it.

If certification fails, show the error text as it is. Do not rerun with different options to
make it pass.

Details: https://github.com/esploro-group/carveout/blob/main/docs/integrations.md#certify-a-decision-in-lean.
