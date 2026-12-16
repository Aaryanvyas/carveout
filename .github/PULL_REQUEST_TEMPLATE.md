## What this changes

<!-- One change per pull request. Link the issue it addresses, if any. -->

## Regulation it depends on

<!-- For rule, exception or corpus changes: the provision ids and the text that justifies the change. -->

## Checklist

- [ ] `uv run ruff check .` and `uv run ruff format --check .` pass
- [ ] `uv run pytest` passes
- [ ] `uv run carveout lint <pack>` passes for every pack touched
- [ ] New or changed behaviour is covered by tests or scenarios
- [ ] Rule statuses are unchanged (new rules are `draft`)
- [ ] CHANGELOG.md updated if users will notice the change
