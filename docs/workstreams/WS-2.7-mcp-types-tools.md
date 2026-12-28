# WS-2.7 — MCP types tools

## Goal
Expose structured C type parsing through `blure-mcp` (`parse_type`) and a per-session type store
(`list_types`), with strict argument validation and parse-error reporting.

## File scope
- `packages/blure.mcp/types_tools.blood` (new)
- `packages/blure.mcp/{state,catalog,tools,tools_tests}.blood` and Server literals in
  `main.blood`/`http_server.blood`
- `docs/*`, `README.md`

## Work items
1. Add `types: Vec<engine.TypeDef>` to MCP `Server` state.
2. Add `parse_type {source}` tool decoding args, calling `engine.parse_c_types`, appending
   parsed definitions to the session and returning structured `TypesOut`; errors include parse
   offset/message.
3. Add `list_types` returning the session store; DTO conversion for kind/size/align/fields.
4. Add catalog schemas/descriptions and dispatch in `handle_tool`.
5. Tests cover parse/list round-trip, malformed C source error and invalid/missing arguments.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
`apply_type` annotations to addresses a la rizin, persistence of types in projects, TUI types
pane, full C declarator grammar and function-pointer types.
