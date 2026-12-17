---
name: carveout-check
description: Check whether a proposed financial action is allowed under UK, EU or US rules before it is taken, with carveout. Use when asked "can I send this promotion", "is this offer allowed", "may we resell these shares", "does this ad comply", or any question about whether a crypto promotion, securities offering, Rule 144 resale, broker-dealer recommendation, adviser ad or order may go ahead under FSMA/FCA, MiCA or SEC rules.
---

# Check an action with carveout

carveout answers with exactly one verdict and cites the clause it relied on. Your job is to turn the
user's description into facts, ask carveout, and report its answer faithfully. Use the carveout
MCP tools (`list_packs`, `check_action`, `explain_rule`); never decide the question yourself.

**Draft rules, no legal review.** Every bundled rule is `status: draft`. Say so in every answer,
and never present a verdict as legal advice or as clearance to act.

## 1. Pick the pack

Call `list_packs`. Choose the pack whose title and jurisdiction match the action (for example
`uk-financial-promotion` for a UK promotion, `uk-crypto-promotions` for a UK crypto promotion,
`eu-mica-casp` for an EU crypto-asset service, `us-rule-144` for a resale of restricted shares).
If no pack covers the action, say that carveout has no pack for it and stop. Do not stretch a
pack to fit.

## 2. Build the facts

- Use only the fact names the pack declares in `list_packs` (`facts`), with their types: `bool`,
  one of the listed enum `values`, or an integer (money in minor units).
- Set a fact only when the user said it or it follows directly from what they said. Leave every
  other fact out: a missing fact is unknown, and carveout escalates on it instead of guessing.
- Never invent a fact to get a cleaner answer. List the facts you set, and why, in your reply.

## 3. Ask carveout

Call `check_action` with `pack` (a bare id, never a path) and `facts`, leaving
`require_approved` at its default (`true`). Because every rule is a draft, the default answer is
`escalate`. If the user wants to know what the draft rules say, call it again with
`require_approved: false` and label that result "what the draft rules say", never as a clearance.

## 4. Report

Translate the verdict into plain words, then give the evidence from the tool result:

| verdict | say |
|---|---|
| `compliant` | allowed by these draft rules on these facts: the only pass |
| `violation` | not allowed: name each finding's rule and its cited provision ids |
| `escalate` | needs a person to decide: list `unknown_facts`, `marked_exceptions` and `unapproved_rules` |
| `not_applicable` | this pack does not cover the action; that is not a pass |

- Quote provision ids exactly as they appear in `findings[].cites` (for example
  `legislation-uk:ukpga/2000/8/section/21(1)`). For the verbatim text, call `explain_rule` with the
  finding's `rule` and quote the cited text from its result; do not paraphrase it as if quoting.
- Give the `decision_id`: the same facts on the same pack always give the same id.
- For `escalate`, turn the unknown facts into plain questions the user can answer, then offer to
  run the check again with their answers.
- Copy nothing from memory: every verdict, rule id, citation and id in your reply comes from a
  tool result in this session.

For a machine-checked certificate of the decision, use the `carveout-certify` skill. More on
verdicts and facts: `carveout guide`, or
https://github.com/esploro-group/carveout/blob/main/docs/integrations.md#mcp-server.
