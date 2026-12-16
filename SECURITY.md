# Security policy

## Reporting a vulnerability

Please report vulnerabilities through GitHub private vulnerability reporting:
[open a report](https://github.com/esploro-group/carveout/security/advisories/new) (Security tab,
"Report a vulnerability"). Don't open a public issue.

Include what you found, how to reproduce it, and the version or commit you tested. We aim to
acknowledge a report within a few working days and will keep you updated until it is fixed.

## Scope

Security issues include, for example:

- a way to make `carveout check` or the MCP tools return `compliant` when the fail-closed rules
  in [SPEC.md](SPEC.md) say they must not;
- a certificate that the Lean kernel accepts for a decision the pack does not make;
- corpus or pack loading that reads or writes outside the intended paths, or runs untrusted code.

A rule that reads the regulation wrongly is a correctness bug, not a security issue. Report it as
a normal issue with the provision citation.

## Supported versions

carveout is pre-1.0. Only the latest commit on `main` is supported.
