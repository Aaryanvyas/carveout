# Contributing to carveout

Thanks for helping. Bug reports, corrections to how a rule reads the regulation, new rules and
new packs are all welcome. Corrections that cite the provision text are especially valuable.

## Finding and claiming work

- Open work is on the [Esploro roadmap board](https://github.com/orgs/esploro-group/projects/1).
  Issues labelled `good first issue` are small, name the files to touch and say what "done" means.
  `domain-review` issues need regulatory knowledge rather than code.
- To claim an issue, comment on it. If there has been no activity for two weeks, someone else may
  pick it up.
- Questions are welcome in the [Esploro Discussions](https://github.com/orgs/esploro-group/discussions).

## Development setup

You need [uv](https://docs.astral.sh/uv/). It installs a suitable Python (3.10 or later) for you.

```sh
git clone https://github.com/esploro-group/carveout.git
cd carveout
uv sync --all-extras          # core, the `ingest` extra (httpx, lxml) and the dev tools
uv run carveout packs         # smoke test: lists the bundled packs
```

## Tests and lint

```sh
uv run ruff check .           # lint
uv run ruff format --check .  # formatting (run `uv run ruff format .` to fix)
uv run pytest                 # unit, scenario, CLI, MCP, property, ingest and Lean tests
for p in packs/*/; do uv run carveout lint "$p"; done   # pack lint, blocking in CI
```

CI runs all of these on Python 3.10 to 3.13.

The Lean tests (`tests/lean`) need Lean 4 and skip when `lake` is not on `PATH` or in
`~/.elan/bin`. To run them, install [elan](https://github.com/leanprover/elan); the toolchain
is pinned in `vendor/lexcore/lean-toolchain` and elan fetches it on first use. CI
runs them in a separate job.

## Web UI

The UI server is Python (`src/carveout/ui/`: a Starlette app and a small JSON API). The front end
is Vue 3 + TypeScript + Tailwind in `ui/`, built with Vite into `src/carveout/ui/static/`. The
build is committed, so `carveout ui` never needs Node. To work on the front end you need Node 22
or later:

```sh
uv run carveout ui --no-browser   # API server on 127.0.0.1:8765
cd ui && npm ci && npm run dev    # Vite dev server with hot reload; proxies /api to :8765
npm run typecheck                 # vue-tsc
npm run build                     # writes src/carveout/ui/static/; commit it with your change
```

CI rebuilds the front end and fails if the committed build is out of date. API tests are in
`tests/test_ui.py`.

README images: `uv run --with pillow python scripts/readme_assets.py` regenerates the banner, the
demo output, the session card and the UI screenshot in `docs/assets/readme/`;
`uv run --with pillow python scripts/screenshots/generate.py` regenerates `docs/assets/screenshots/`.

Coding agents: see [AGENTS.md](AGENTS.md).

## Adding or changing a rule

Read [SPEC.md](SPEC.md) first: it is the contract between the engine, the ingester and the Lean
exporter.

1. Make sure the provision is in the verbatim corpus (`vendor/lexcore/corpus/`). The corpus is
   maintained in lexcore and vendored here: if a provision is missing, it is ingested there
   (`python -m lexcore.ingest ecfr "17 CFR 230.144"`) and the snapshot is refreshed with
   `uv run python scripts/sync_lexcore.py --from <lexcore checkout>`. Never edit
   `vendor/lexcore/` by hand; `tests/test_vendor_lexcore.py` checks its checksums.
2. Write the rule in `packs/<pack>/rules/*.yaml`. Cite provision ids, not prose. New rules start
   at `status: draft`.
3. Account for every carve-out marker in the provisions you cite: encode it (`encoded` with a
   `when`), mark it as known but not yet encoded (`marked`, with a `reason`) or exclude it
   (`excluded`, with a `reason`). Lint L1 fails until every marker is handled.
4. Add scenarios in `packs/<pack>/scenarios/*.yaml`, including near misses, unknown facts
   (which must escalate) and each exception that applies.
5. Run `uv run carveout lint <pack>` and `uv run pytest`.

Only maintainers move a rule to `reviewed` or `approved`. Nobody has done legal review of the
packs yet, so please don't change a status in a pull request.

## Adding a pack

Create `packs/<pack-id>/` with `pack.yaml` (header, `corpus_roots`, fact schema, scope),
`rules/`, `scenarios/` and, if several rules share exceptions, `exceptions/`. Existing packs such
as `packs/us-rule-144` are compact examples. Add the pack to the table in the README.

## Pull requests

- Fork, branch from `main`, and open a pull request against `main`.
- Keep each pull request to one change, with tests or scenarios that cover it.
- Make sure lint, formatting and tests pass locally.
- Explain any change to verdict behaviour and cite the provision text it depends on.
- No CLA or DCO sign-off is needed. By contributing you agree that your contribution is
  licensed under the project's [Apache-2.0 licence](LICENSE).

## Credit, and getting hired

- Every merged pull request puts you on this project's contributor wall and the [org wall](https://github.com/esploro-group), and you are credited by GitHub handle in the release notes.
- An [`integration` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Aintegration&type=issues) credits you on the walls of both projects it connects, and a no-code [`listing` issue](https://github.com/search?q=org%3Aesploro-group+is%3Aissue+is%3Aopen+label%3Alisting&type=issues) credits you once the list merges your entry. See [ways to contribute](https://github.com/esploro-group/.github/blob/main/notes/contributing-paths.md).
- Once you have a merged contribution, a complete GitHub profile and your own profile picture, add yourself to **[Esploro talent](https://github.com/esploro-group/talent)**, the hub where organisations find people for the new era of financial work. Your page links your merged pull requests as proof of work.

Contributions stay volunteer. Esploro doesn't broker work or take fees; organisations contact you directly.

## Conduct

This project follows the [Code of Conduct](CODE_OF_CONDUCT.md). Report security issues as
described in [SECURITY.md](SECURITY.md), not in public issues.
