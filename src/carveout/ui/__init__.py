"""Local web UI: ``carveout ui`` (needs the ``ui`` extra: starlette and uvicorn).

The front end is a Vue 3 + Tailwind app in ``ui/`` at the repository root. ``npm run build``
writes it to ``static/`` here, and the built files are committed, so running the UI never needs
Node.
"""
