# WS-2.8/2.9 — MCP demangle / inquiry / diff_file integration

## Goal
Expose the engine's Itanium demangler, file magic inquiry and bounded binary diff through MCP
tools with strict argument validation and structured results.

## File scope
- `packages/blure.mcp/tools_extra.blood` (new)
- `packages/blure.mcp/{catalog,tools,tools_tests}.blood`
- `docs/*`, `README.md`, `handoff.md`

## Work items
1. `demangle {name}` calls `engine.demangle`, enforces 1..4096 byte input, returns
   `{input, demangled}` or error for non-mangled/unsupported names.
2. `inquiry` requires an open binary and returns format/arch/bits/entry plus
   `engine.identify(img.data)` magic hits `{name, description}`.
3. `diff_file {path}` reads another file via `std.sys.Fs`, calls `engine.diff_bytes` against
   the open image, converts hunks to hex, returns bounded summary/hunks/truncated flag and
   I/O/argument errors.
4. Tests cover successful demangle/error, inquiry before/after open, self-diff zero hunks,
   missing file and invalid arguments.

## Commands
`blood check`, `blood test packages/blure.mcp`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries, run both PTY scripts.

## Out of scope
MCP binary diff of two arbitrary non-open files, structured magic tables/MIME, demangling
options (params/return toggles), TUI panes for demangle/inquiry/diff.
