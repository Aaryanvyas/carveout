<p align="center">
  <img src="docs/assets/logo.svg" width="240" alt="carveout" />
</p>

<h3 align="center">Check a financial action against the exact text of the regulation.</h3>

<p align="center">
  A verdict that cites the provision, escalation instead of a false "compliant", and a
  reproducible decision id for audit, optionally proved by the Lean 4 kernel.
</p>

<p align="center">
  <a href="https://github.com/esploro-group/carveout/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/esploro-group/carveout/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: Apache-2.0" src="https://img.shields.io/badge/license-Apache--2.0-14324f.svg"></a>
  <a href="pyproject.toml"><img alt="Python 3.10+" src="https://img.shields.io/badge/python-3.10%2B-14324f.svg"></a>
  <a href="#quickstart"><img alt="MCP server: stdio" src="https://img.shields.io/badge/MCP-stdio-14324f.svg"></a>
  <a href="#status"><img alt="Status: draft rules, no legal review" src="https://img.shields.io/badge/status-draft-b79b52.svg"></a>
</p>

Before a crypto promotion goes out, a private placement opens, restricted shares are resold or an
order hits the market, carveout gives a compliance team one of four answers: `compliant`,
`violation`, `escalate` or `not_applicable`. Every finding cites the provision behind it.

<a id="status"></a>

> [!WARNING]
> **Draft rules, no legal review.** Every rule in `packs/` has `status: draft`, and no lawyer
> has reviewed any of them. By default carveout therefore escalates rather than calling anything
> compliant. Do not rely on any verdict for a real decision.

carveout is the regulation-accuracy core of the Esploro compliance tools. For wiring compliance
checks into agent frameworks (LangChain, LangGraph, CrewAI, AutoGen, Claude Agent SDK), see
[regulog](https://github.com/esploro-group/regulog). carveout grew out of an earlier prototype, which is now
regulog.

![carveout check on an EU crypto marketing communication. The verdict is VIOLATION: rule eu.mica.art7.1d.white_paper_not_stated_published fires and cites MiCA Art 7(1) and 7(1)(d) (eurlex:32023R1114:art7(1)(d)), with the decision id, and the command exits with code 3](docs/assets/screenshots/check-violation.png)

<sub>A real run on <code>examples/eu-mica-promotion.yaml</code>: an EU offer of a crypto-asset whose
marketing communication doesn't say that the white paper is published or give the offeror's
contacts. Both runs use <code>--no-require-approved</code> so the draft rules can decide; without it
they escalate.</sub>

![The same check after the fact promo.states_white_paper_published_with_contacts is deleted from the facts file. The verdict is ESCALATE, not COMPLIANT: the same rule and MiCA Art 7(1)(d) citation are listed with "unknown facts: promo.states_white_paper_published_with_contacts", and the command exits with code 4](docs/assets/screenshots/check-escalate.png)

<sub>Fail closed: remove one fact and the answer becomes <code>escalate</code>, never
<code>compliant</code>.</sub>

## What a compliance team gets

- **A verdict that cites the exact provision.** Rules cite provision ids in a verbatim corpus
  ingested from eCFR, EUR-Lex and legislation.gov.uk, and each provision is pinned by the sha256
  of its text. If the text changes, a reviewed or approved rule drops back to draft.
- **Escalation instead of a false "compliant".** Verdicts use strong Kleene three-valued logic
  with no defaults. An unknown fact, a carve-out that is known but not yet encoded, or a rule
  nobody has approved can never produce `compliant`; the tool asks a human instead.
- **Every carve-out handled or escalated.** Regulation is full of "unless", "except" and "does
  not apply to". The ingester flags each one, and lint L1 fails until every rule that cites the
  provision encodes it, marks it as unknown (so it escalates) or excludes it with a reason.
- **Decisions checked by the Lean 4 kernel.** `carveout certify` exports the pack to Lean 4 and
  has the kernel check that the pack's semantics give that decision on those facts.
- **A reproducible decision id for audit.** `decision_id` is the sha256 of the canonical decision
  record, so the same facts on the same pack version always give the same id.
- **Rule packs across EU MiCA, UK FSMA/FCA and US SEC rules**, listed below, plus a CLI and a
  read-only MCP server.

## Jobs the packs cover today

| job | pack | rules | scenarios |
|-----|------|------:|----------:|
| Clear a UK financial promotion: FSMA s21 and the FPO 2005 exemptions | `uk-financial-promotion` | 1 | 69 |
| Clear a UK cryptoasset promotion: COBS 4.12A/B, PERG 8.37 (delegates s21 to the pack above) | `uk-crypto-promotions` | 14 | 27 |
| Clear an EU crypto offer, admission or marketing communication: MiCA Title II, Arts 4-14 | `eu-mica-crypto` | 38 | 139 |
| Check a crypto-asset service provider's conduct: MiCA Title V | `eu-mica-casp` | 23 | 84 |
| Screen for crypto market abuse: MiCA Title VI | `eu-mica-market-abuse` | 11 | 42 |
| Check a Reg D 506(b) or 506(c) offering, with Rule 501 definitions and 506(d)/(e) | `us-reg-d` | 13 | 70 |
| Check a Rule 144 resale of restricted or control securities | `us-rule-144` | 7 | 38 |
| Pre-trade market-access controls for broker-dealers (17 CFR 240.15c3-5) | `us-market-access` | 12 | 36 |
| Check a broker-dealer recommendation under Reg BI (17 CFR 240.15l-1) | `us-reg-bi` | 12 | 34 |
| Check an investment adviser ad under the Marketing Rule (17 CFR 275.206(4)-1) | `us-ia-marketing` | 21 | 86 |
| Securities Act s5 and s17(b) anti-touting, Form CRS | `us-sec-offerings` | 3 | 16 |

`uk-crypto-promotions` and `us-sec-offerings` still cite a paraphrase fixture
(`tests/fixtures/corpus`) for the FCA Handbook, the US Code and 17 CFR 240.17a-14. All the other
packs cite the verbatim corpus in `corpus/`.

## Worked example: a Rule 144 resale

A non-affiliate wants to resell restricted shares of a reporting issuer, five months after
buying them. Facts go in a YAML file (this one is
[`examples/rule-144-resale.yaml`](examples/rule-144-resale.yaml)). A `null` or missing fact means
"unknown".

```yaml
sale.relies_on_rule_144: true
seller.affiliate: false
securities.restricted: true
seller.capacity: other
issuer.reporting_90d: true
issuer.reporting: true
issuer.filed_reports_12m: true
issuer.xbrl_submitted_12m: true
holding.full_months_elapsed: 5
issuer.shell_status: never_shell
sale.part_of_evasion_plan: false
```

`--no-require-approved` lets the draft rules decide, so you can see what they say:

```console
$ carveout check us-rule-144 --facts examples/rule-144-resale.yaml --no-require-approved
verdict: VIOLATION
pack: us-rule-144 0.2.0 (digest da66d98402e2fa56)
decision_id: 8916cd8cfd5d127af1b5b26d5043c687231196accc0c2937b2d3406f41857ef9
note: --no-require-approved: draft/reviewed rules counted as approved
  [violation] us.144.d.holding_period (draft) cites ecfr:17-CFR-230.144(d)(1)(i), ecfr:17-CFR-230.144(d)(1)(ii)
  - us.144.d.holding_period: violation
$ echo $?
3
```

The six-month holding period for a reporting issuer hasn't run, and the finding cites
17 CFR 230.144(d)(1). With seven months the verdict is `COMPLIANT` (exit code 0). If the holding
period is unknown (`holding.full_months_elapsed: null`), the verdict is `ESCALATE` and lists
`unknown facts: holding.full_months_elapsed`; it is never `COMPLIANT`. Without
`--no-require-approved`, the default, all three cases escalate, because no rule in the pack has
been approved.

## Install

carveout is not on PyPI yet. Install it from a clone with [uv](https://docs.astral.sh/uv/):

```sh
git clone https://github.com/esploro-group/carveout.git
cd carveout
uv sync --all-extras        # the `ingest` extra adds httpx and lxml
uv run carveout packs       # list the bundled packs
```

`carveout certify` and `carveout export-lean --build` also need Lean 4. Install
[elan](https://github.com/leanprover/elan); it fetches the pinned toolchain
(`leanprover/lean4:v4.36.0`) on first use.

## Quickstart

```sh
uv run carveout packs                                 # list packs
uv run carveout lint us-rule-144                      # L1-L6, blocking in CI (L6 warns only)
uv run carveout report us-rule-144                    # coverage: rule/exception status, markers
uv run carveout explain us-rule-144 us.144.d.holding_period
uv run carveout check us-rule-144 --facts examples/rule-144-resale.yaml [--no-require-approved] [--json]
uv run carveout certify us-rule-144 --facts examples/rule-144-resale.yaml   # needs Lean 4
uv run carveout mcp                                   # read-only MCP server on stdio
```

`carveout check` exit codes: 0 compliant, 3 violation, 4 escalate, 5 not_applicable, 1 pack or
input error, 2 usage error. Only `compliant` exits 0, so a script can't mistake any other answer
for a pass. Facts are a YAML or JSON mapping, flat (`promo.targets_gb: true`) or nested
(`promo: {targets_gb: true}`). Undeclared names and ill-typed values are rejected.

The MCP server exposes `check_action(pack, facts, require_approved=True)`,
`explain_rule(pack, rule_id)`, `list_packs()` and `lint_pack(pack)`, all annotated read-only,
non-destructive, idempotent and closed-world.

## How it works

```mermaid
flowchart LR
    A["Regulation text<br/>eCFR, EUR-Lex,<br/>legislation.gov.uk"] -->|carveout ingest| B["Verbatim corpus<br/>sha256 per provision,<br/>carve-out markers"]
    B --> C["Rule pack<br/>YAML rules citing<br/>provision ids"]
    C -->|carveout lint| D["Lint<br/>every marker handled (L1)"]
    D --> E["carveout check<br/>verdict + decision id"]
    E -->|carveout certify| F["Lean 4 kernel<br/>checks the decision"]
```

1. **Ingest the regulation verbatim.** `uv run carveout ingest ecfr "17 CFR 230.144"` (also
   `legislation-uk uksi/2005/1529`, `eurlex 32023R1114`, `fca-handbook "COBS 4"`; add
   `--as-of YYYY-MM-DD` for a point-in-time version) writes `corpus/<source>/<doc>.jsonl`: one
   provision per line, with its sha256 and the carve-out markers the detector found ("unless",
   "except", "does not apply to", ...).
2. **Write rules** in `packs/<id>/` that cite provision ids, and **lint** until clean with
   `uv run carveout lint <id>`. Lint L1 fails until every carve-out marker of every cited
   provision is handled.
3. **Check** an action with `uv run carveout check <id> --facts facts.yaml`.
4. **Certify** the decision in Lean 4 with `uv run carveout certify <id> --facts facts.yaml`. It
   exports the pack as a Lake project, builds it, and has the Lean kernel check that the pack's
   semantics give the engine's decision on those facts (or `--expect '{"verdict": "violation"}'`).
   Delegated packs are certified first. `uv run carveout export-lean <id> out/ --build` exports
   the project on its own. The project includes generic theorems (fail-closed properties,
   monotonicity in the facts) and per-pack checks such as "every marker is handled".

![carveout report for the eu-mica-crypto pack: 38 rules, all draft; 216 exceptions (184 encoded, 1 marked, 31 excluded); 537 exception markers in cited provisions with 0 unhandled; 139 scenarios with 0 failing; lint 0 errors](docs/assets/screenshots/report.png)

<sub><code>carveout report</code> shows how every carve-out in the cited MiCA text is handled
(detail lines filtered out).</sub>

![carveout certify on the EU crypto promotion example. The output reads "certificate: PASSED", with the expected verdict violation matching the engine's verdict and decision id, the certificate's sha256, and exit code 0](docs/assets/screenshots/certify.png)

<sub><code>carveout certify</code> exports the pack to Lean 4, and the Lean kernel checks that the
pack's semantics give <code>violation</code> on those facts.</sub>

### Fail-closed semantics

- There is exactly one answer: `compliant`, `violation`, `escalate` or `not_applicable` (the
  pack's scope is definitely not met). `not_applicable` is not compliant:
  `Decision.is_compliant()` is true only for `compliant`, and a `Verdict` has no truth value.
- Evaluation uses strong Kleene three-valued logic with no defaults. An absent fact is unknown.
- With `require_approved` (the default), any rule that is not `approved` and might apply forces
  `escalate`: a draft rule that did not fire cannot vouch for compliance.
- A hypothesis property test checks that forgetting facts never turns a non-compliant answer into
  `compliant`. Differential tests compare the engine, an independent reference evaluator and the
  Lean model on random inputs.
- A reviewed or approved rule whose cited text changes drops back to draft.

### Carve-outs: handled or escalated

Regulation is full of carve-outs. The ingest detector flags each one as a marker, and lint L1
makes every rule that cites the provision account for every marker in one of three ways:

- **encoded**: the carve-out is a condition (`when`). If it holds, the rule does not fire.
- **marked**: the carve-out is known but not encoded yet. It counts as *unknown*, so a rule that
  would otherwise fire escalates instead. An optional `when` limits it to the cases it can reach.
- **excluded**: it is not a carve-out from this rule (a detector false positive, or relief
  handled elsewhere). It needs a reason and is listed in `carveout report`.

A pack's scope (`scope_handles`) or a fact whose definition absorbs the carve-out (fact
`cites`/`handles`) can also handle markers. Exceptions shared by many rules live in
`exceptions/*.yaml` and are used as `- use: <id>`. A rule can ask another pack for its verdict
(`{pack: [uk-financial-promotion, compliant]}`). If that pack escalates, the answer is unknown.

## Writing rules

[SPEC.md](SPEC.md) is the contract and has the full grammar. A rule
`fires = applies AND violated AND NOT (any exception)`. Every exception marker in a provision a
rule cites, including through its exceptions, must be listed in some exception's `handles` (L1).
Reusable conditions go in `pack.yaml` under `conditions:` and are used as `{ref: name}`.
Scenarios (`scenarios/*.yaml`) are golden tests: `facts`, an optional `require_approved`, and
`expect: {verdict, findings: {rule_id: violation|escalate}}`, matched exactly.

Packs find their corpus through `corpus_roots` in `pack.yaml` (relative to the pack), after any
`--corpus DIR` and `$CARVEOUT_CORPUS_PATH`. Packs are found by id under `$CARVEOUT_PACKS_PATH`,
`./packs` and the repository's `packs/`.

## Layout

```
src/carveout/model.py        Tri, conditions, FactSpec, Rule, RuleException, Pack, Finding, Verdict
src/carveout/dsl.py          YAML pack loading, pack discovery, corpus roots
src/carveout/engine.py       evaluator, verdicts, Decision record
src/carveout/lint.py         lint, coverage report, rule explanations
src/carveout/provenance.py   text hashes, pack digest, decision ids
src/carveout/corpus.py       corpus JSONL and provision lookup
src/carveout/cli.py          typer CLI
src/carveout/mcp_server.py   MCP server (official MCP Python SDK)
src/carveout/ingest/         source connectors, segmenter, carve-out marker detector
src/carveout/lean/           Lean 4 exporter, certificates, reference evaluator, differential tests
packs/                       rule packs
examples/                    example facts files
scripts/screenshots/         regenerates the README screenshots from real runs
corpus/                      verbatim ingested provisions, with MANIFEST.json
tests/fixtures/corpus/       paraphrase corpus (regenerate: uv run python tests/fixtures/build_corpus.py)
```

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) for setup, tests and how to add a rule or a pack.
Corrections that cite the provision text are especially welcome. Please follow the
[Code of Conduct](CODE_OF_CONDUCT.md), and report vulnerabilities as described in
[SECURITY.md](SECURITY.md).

## License

Apache-2.0; see [LICENSE](LICENSE). The regulatory text under `corpus/` keeps its source licence:
UK legislation under the Open Government Licence v3.0, EU law under the Commission reuse policy
(Decision 2011/833/EU), and US federal regulations in the public domain.
