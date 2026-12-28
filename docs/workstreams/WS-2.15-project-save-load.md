# WS-2.15 — Native JSON project save/load

## Goal
Persist and restore a minimal native project (binary path + seek cursor) as versioned JSON
through MCP tools, with strict argument and file validation.

## File scope
- `packages/protocol/protocol.blood` (`ProjectFile` v1 DTO)
- `packages/blure.mcp/project.blood` (new), `{catalog,tools,tools_tests}.blood`
- `docs/*`, `README.md`

## Work items
1. DTO `ProjectFile { version, path, seek }` (`version: 1`).
2. `save_project {path}` writes compact JSON using `std.sys.Fs.write`; errors on no image,
   invalid args/unknown fields or I/O failure; returns the saved project as structured JSON.
3. `load_project {path}` reads/decodes JSON, rejects invalid JSON and versions != 1, loads the
   binary with `engine.load` (rejecting unknown formats), restores `seek`, returns info.
4. Tests round-trip path/seek, reject missing/bad/future project files and invalid args.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Annotations/bookmarks/comments in projects, config key/value store, TUI project commands,
project migration beyond rejecting unknown versions, encrypted/portable projects.
