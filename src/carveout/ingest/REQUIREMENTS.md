# carveout.ingest dependencies

For core to merge into `pyproject.toml` (ingestion is the only user):

- `httpx>=0.27` — fetching (imported lazily; offline parsing and tests do not need it)
- `lxml>=5` — CLML, eCFR and Cellar XHTML parsing

Test-only: `pytest`. Run without the core package installed:

    uv run --no-project --with httpx --with lxml --with pytest env PYTHONPATH=src pytest tests/ingest

Environment: `CARVEOUT_INGEST_CACHE` (raw download cache, default `~/.cache/carveout/ingest`),
`CARVEOUT_FCA_EXPORT_DIR` (local FCA Handbook export, see `sources/fca.py`).
