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
- `carveout demo`: a guided tour of every verdict on bundled UK, EU and US packs, offline, with
  the cited verbatim text, decision ids, delegation and, if Lean is installed, a certificate.
- `carveout guide` (`--json`): stable usage for people and coding agents. Bare `carveout` prints
  an overview; `carveout --version`.
- `--json` errors: `{"error": {"type", "message"}}` on stdout. `carveout packs --json` lists
  title, version, rules, scenarios and delegates.
- `carveout ui` (extra `ui`): a local web UI (Vue 3 + Tailwind, prebuilt) over a small JSON API:
  the tour, every pack's rules with verbatim cited text and carve-out handling, checks with a
  strong-Kleene trace, coverage and lint, Lean certification jobs and the MCP view.
- The wheel bundles the packs and the corpus, so `uvx --from git+...` works without a clone.
- AGENTS.md and llms.txt.
- A public Python API (`carveout.__all__`): `load_pack` (by id or directory), `check`,
  `Decision`, `Finding`, `Verdict`, `verify_record` and `certify`.
- docs/integrations.md: every integration surface (Python, CLI in CI and pre-commit, MCP in
  Claude Code, Claude Desktop, Cursor and VS Code, the local HTTP API, decision records, Lean
  certificates, regulog), each verified by a test; every code block on the page is executed by
  the test suite. Examples in `examples/python/` and `examples/ci/`.

### Changed

- The corpus, the Python code that fetches, parses and verifies it, and the Lean semantics
  (`Carveout.Core`, `Theorems`, `Lits`, `Audit`) moved to lexcore, which carveout vendors in
  `vendor/lexcore/` (source commit in `LEXCORE_COMMIT`, checked `CHECKSUMS`; refresh with
  `scripts/sync_lexcore.py`). The Lean namespace is now `Lexcore`: exported projects import
  `Lexcore.Core`, so certificate files (and their `cert_sha256`) differ from earlier versions.
  Pack digests, decision ids and verdicts are unchanged. `carveout.corpus`, `carveout.ingest.*`
  and `carveout.provenance` keep their import paths. The corpus manifest schema is now
  `lexcore-corpus-manifest/1`.

### Fixed

- The MCP tools accept only bare pack ids and keep server paths out of results and errors
  (part of #28).
- Lean certificates for large packs (`uk-financial-promotion`) no longer hit the default
  `maxRecDepth`.
- `carveout certify --expect violation`: a bare, unquoted verdict is accepted, as documented,
  instead of failing with a JSON decode error.
