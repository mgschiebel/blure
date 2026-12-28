# Security Policy

## Status

blure is pre-alpha. It parses untrusted binaries, accepts untrusted MCP input, and will
eventually drive a debugger. Treat every input as hostile.

## Reporting a vulnerability

Please do **not** open a public issue for a potentially exploitable problem. Report it privately
using GitHub's security advisory feature on this repository (Security → Report a vulnerability),
or contact a maintainer directly on GitHub.

Include:

- Affected package/file and commit or version.
- A minimal reproduction (a binary or input that triggers it, if shareable).
- Impact: crash, memory issue, hang, information leak, MCP auth bypass, etc.

We will acknowledge reports as quickly as we can and credit reporters unless you ask otherwise.

## Secret hygiene

Do not commit tokens, private keys, certificates, `.env` files, credentials or other secrets —
in code, tests, scripts, issues, or Markdown documentation (including `handoff.md`). Use
environment variables or runtime-generated test tokens; test fixtures must be obvious
placeholders. `.gitignore` excludes common secret file patterns, CI runs
`python3 scripts/check_secrets.py`, and contributors should run it before pushing (and use
`gitleaks detect` when available). If a secret is ever committed, treat it as compromised:
rotate it first, then purge it from history.

## Scope and known limitations

- The Blood compiler/toolchain is an external dependency; report Blood bugs upstream
  (<https://github.com/anomalyco/blood>), but document workarounds here in
  `docs/BLOOD_NOTES.md`.
- Blood's cryptography and TLS packages are unaudited pre-alpha code. Remote MCP/daemon modes
  require bearer auth and TLS (per `docs/DECISIONS.md`), but this is not a production security
  guarantee until Blood's crypto/TLS is audited. Flag any new crypto surface in review.
- `blure-mcp` remote/daemon modes (`--listen`) require bearer auth and TLS, and their `/rpc`
  session model is still a first slice (one shared engine session, no per-client isolation).
  Do not expose a development build to untrusted networks.
- Parsers (ELF/PE/Mach-O/etc.) must bounds-check all reads and reject malformed input. Fuzz-style
  property tests and malformed-input regression tests are welcome.
