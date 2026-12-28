# WS-2.15 — MCP session config system

## Goal
Provide bounded per-session config defaults (`get_config`/`set_config`) and apply them to
disassembly, hexdump and raw-read default sizes/counts.

## File scope
- `packages/blure.mcp/state.blood`, `config_tools.blood` (new)
- `packages/blure.mcp/{catalog,tools,tools_analysis,tools_tests,main,http_server}.blood`
- `docs/*`, `README.md`

## Work items
1. `SessionConfig` with `default_disasm_count` (16), `default_hexdump_len` (64),
   `default_read_len` (64), stored on `Server` for stdio/HTTP sessions.
2. `get_config` returns current values as structured JSON; `set_config` accepts optional
   fields, rejects unknown arguments and out-of-range values (`1..4096`, `1..1048576`),
   updates session state and returns the result.
3. Use config defaults in `disassemble`, `hexdump` and `read_bytes` when request args omit
   sizes/counts.
4. Tests verify defaults, updates, invalid bounds and unknown fields.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Persisted config files/theme/keymap/layout settings, CLI flags, per-tool overrides beyond
the three defaults, TUI config integration.
