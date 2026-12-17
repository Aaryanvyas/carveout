---
name: carveout-explain
description: Find which regulation provisions apply to an activity, and quote their exact text, with carveout's rule packs. Use when asked which MiCA, FSMA, FPO, COBS or SEC rule articles apply to a business activity or product, what a carveout rule checks, why a carveout verdict came out the way it did, or for the verbatim text of a cited provision.
---

# Explain which rules apply, with the exact text

carveout's rule packs cite regulation verbatim, each provision pinned by the sha256 of its text.
Answer from the packs through the carveout MCP tools, not from memory.

**Draft rules, no legal review.** The packs cover only part of each regulation, and nobody has
reviewed them. Say which pack you used and that it may not cover everything that applies.

## Which provisions apply to an activity

1. Call `list_packs` and pick the packs that match the activity and jurisdiction (several may).
   Read the `facts` they declare: their `doc` strings say which article each fact comes from.
2. Call `check_action` with only the facts the user's description settles, usually the scope
   facts (where the activity happens, what kind of product, what service). Leave the rest out.
3. Every finding in the result is a rule that may apply on those facts. Each one's `cites` lists
   the provision ids it relies on, and its `unknown_facts` are the questions that would decide it.
   If `verdict` is `not_applicable`, the pack's scope is not met: say so.
4. For the provisions that matter, call `explain_rule` with the finding's `rule` and quote the
   cited text from the result.

Group the answer by provision (article or section), with the rule id and a one-line plain summary
of what it requires, then the open questions. Do not add provisions the tools did not return; if
you think something else may apply, say it is outside the pack.

## Explain a rule or a verdict

- `explain_rule(pack, rule_id)` returns the rule's conditions, its exceptions (encoded, marked or
  excluded, each with a reason) and the verbatim text of each cited provision. A rule fires when
  it applies AND is violated AND no exception holds.
- A marked exception is a carve-out the pack knows about but has not encoded yet; it makes the
  rule escalate rather than pass. Say that plainly when it is the reason for an escalation.
- Quote text exactly. If you summarise, say it is your summary.

Packs and what each covers: https://github.com/esploro-group/carveout#jobs-the-packs-cover-today.
