# vendor/lexcore

A snapshot of [lexcore](https://github.com/esploro-group/lexcore) (private for now): the
regulation corpus, the `lexcore` Python package and the Lean library (`Lexcore/`: the core, the
generated corpus modules and the formalisations). carveout vendors it until both repositories are
public. See `docs/lexcore.md` for what carveout uses and how to bump the snapshot.

- `LEXCORE_COMMIT`: the lexcore commit this snapshot was taken from.
- `CHECKSUMS`: sha256 of every other file here; `tests/test_vendor_lexcore.py` checks it.

Do not edit these files. Change lexcore, then run
`uv run python scripts/sync_lexcore.py --from <lexcore checkout>` and commit the result.
