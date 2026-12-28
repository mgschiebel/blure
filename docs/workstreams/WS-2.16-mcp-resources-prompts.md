# WS-2.16 — MCP resources and prompts

## Goal
Advertise static MCP resources and prompt templates from `blure-mcp` and handle `resources/read`
and `prompts/get` across both stdio and authenticated HTTP transports.

## File scope
- `packages/blure.mcp/resources.blood` (new)
- `packages/blure.mcp/{catalog,tools,tools_analysis,main,http_server,tools_tests}.blood`
- `packages/blure.mcp/package.blood` (+`jsonrpc` dep)
- `docs/*`, `README.md`

## Work items
1. Static resources: `blure://session/info`, `blure://binary/snapshot`,
   `blure://binary/functions`, `blure://binary/relocs` (JSON payloads).
2. Static prompts: `triage` (optional `focus`), `explain_function` (required `function`),
   `find_strings` (required `query`); missing/unknown prompts and unknown resources return
   JSON-RPC errors (`jsonrpc.ERR_INVALID_PARAMS` / `mcp.ERROR_RESOURCE_NOT_FOUND`).
3. Unified `dispatch_event` helper used by stdio, HTTP and tests to route CallTool /
   ReadResource / GetPrompt; refactor `info_out_for` and expose `to_function_out`.
4. Tests verify resource/prompt listing, before/after-open reads, JSON payloads, unknown
   resource error and prompt argument validation.

## Commands
`blood pkg lock`, `blood check`, `blood test`, `blood lint`, build both binaries, run both PTY
scripts.

## Out of scope
Dynamic resource/prompt lists with change notifications, resource templates, prompt
pagination, resource subscriptions, SSE streaming.
