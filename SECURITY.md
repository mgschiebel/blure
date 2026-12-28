# Security Policy

## Status

blood-cutter is pre-alpha. It parses untrusted binaries, accepts untrusted MCP input, and will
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

## Scope and known limitations

- The Blood compiler/toolchain is an external dependency; report Blood bugs upstream
  (<https://github.com/anomalyco/blood>), but document workarounds here in
  `docs/BLOOD_NOTES.md`.
- Blood's cryptography and TLS packages are unaudited pre-alpha code. Remote MCP/daemon modes
  require bearer auth and TLS (per `docs/DECISIONS.md`), but this is not a production security
  guarantee until Blood's crypto/TLS is audited. Flag any new crypto surface in review.
- `cutter-mcp` remote/daemon modes are planned with authentication as an explicit design item.
  Do not expose a development build to untrusted networks.
- Parsers (ELF/PE/Mach-O/etc.) must bounds-check all reads and reject malformed input. Fuzz-style
  property tests and malformed-input regression tests are welcome.
