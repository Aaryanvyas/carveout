# Changelog

All notable changes are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [0.1.0] - Unreleased

First public version.

### Added

- Fail-closed engine with strong-Kleene three-valued evaluation. Verdicts are `compliant`,
  `violation`, `escalate` and `not_applicable`; unknown facts, marked carve-outs and unapproved
  rules can never produce `compliant`.
- Verbatim corpus ingestion from eCFR, EUR-Lex, legislation.gov.uk and the US Code (FCA
  Handbook from a local export), with sha256-pinned provisions and a carve-out marker detector.
- Pack lint (L1 to L6). L1 requires every carve-out marker in a cited provision to be encoded,
  marked or excluded.
- Lean 4 exporter, per-decision certificates checked by the Lean kernel, and differential tests
  between the engine, a reference evaluator and the Lean model.
- Draft rule packs: `eu-mica-crypto`, `eu-mica-casp`, `eu-mica-market-abuse`,
  `uk-financial-promotion`, `uk-crypto-promotions`, `us-reg-bi`, `us-ia-marketing`, `us-reg-d`,
  `us-rule-144`, `us-market-access` and `us-sec-offerings`.
- `carveout` CLI (`packs`, `lint`, `report`, `explain`, `check`, `ingest`, `export-lean`,
  `certify`, `mcp`) and a read-only MCP server.
