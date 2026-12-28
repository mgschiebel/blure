# WS-2.7 — MCP apply_type

## Goal
Associate parsed C type names with virtual addresses in an MCP session and expose the
association through `list_types`.

## File scope
- `packages/blure.mcp/types_tools.blood`, `state.blood`
- `packages/blure.mcp/{catalog,tools,tools_tests,main,http_server}.blood`
- `docs/*`, `README.md`, `handoff.md`

## Work items
1. Add `AppliedType { addr, name }` list to MCP `Server`.
2. `apply_type {addr, name}` validates args/type existence, replaces an existing association
   at the same address or appends a new one, and returns `{addr, name, size, align}`.
3. Extend `TypesOut`/`list_types` with applied entries resolved against parsed types.
4. Tests cover apply/list round-trip, unknown type and invalid arguments.

## Commands
`blood check`, `blood test`, `blood lint`, `python3 scripts/check_secrets.py`, build both
binaries, run both PTY scripts.

## Out of scope
Persisting applied types in projects, applying types to function/variable decompilation,
TUI types pane/markers, type-aware memory decoding.
