# WS-1.5 — MCP analysis tools

## Goal

Extend `cutter-mcp` with structured tools for disassembly, functions, xrefs, search, and
analysis, and add automated tests that drive the MCP session state machine. Also expose
`list_segments` (already in the engine model) and keep the existing tools working.

## Background / references

- Current server: `packages/cutter.mcp/{main.blood, catalog.blood, tools.blood, state.blood}`.
- Reference MCP usage (Blood skill): `mcp.Session.feed` + `mcp.stdio.Runner`; tool result
  helpers `mcp.Tool.Result.text/error/structured`; args decoding via
  `call.decode<T>()` with `@derive(std.Json) @std.Json(deny_unknown_fields)`.
- Blood `mcp` package README: `~/.cache/blood/v1/pkgs/*/README.md` (search for "mcp").
- Engine APIs landing in parallel:
  - WS-1.3: `engine.decode_x86_64(bytes, addr) -> Option<Instruction>`,
    `engine.disassemble_x86_64(img, addr, count) -> Vec<Instruction>` (names may settle at
    integration).
  - WS-1.4: `engine.analyze(img) -> Analysis` (functions + xrefs), `Function`, `BasicBlock`,
    `Xref`.
  - Already present: `engine.Image`, `img.functions()`, `img.sections`, `img.symbols`,
    `img.strings`, `img.read_at`.

If WS-1.3/WS-1.4 are not merged yet, implement tools against the documented interfaces and
stub the engine calls in a way that compiles now, with a clear TODO; or coordinate at
integration. Do not break the existing 9 tools or their schemas.

## File scope

Own:

- `packages/cutter.mcp/**` (all files)
- New `packages/cutter.mcp/tools_tests.blood`

Do not edit `packages/engine/**` or `packages/cutter.tui/**`; if engine APIs are missing,
report the gap instead of editing engine files outside your scope (coordinate, or use only
existing APIs).

## Interfaces (new tools)

Add to the catalog (schemas validated by `mcp.Schema.parse`) and handlers:

| Tool | Args | Result |
|---|---|---|
| `list_segments` | `{}` | `{ segments: [{ name, addr, size, offset, read, write, exec, kind }] }` |
| `disassemble` | `{ "addr"?: integer, "count"?: integer }` | `{ instructions: [{ addr, size, bytes_hex, mnemonic, operands }] }`; default addr = seek, count = 16 (cap 4096) |
| `list_functions` | `{}` | `{ functions: [{ name, addr, size, blocks }] }` using engine functions/analysis |
| `function_at` | `{ "addr": integer }` | function info (or error when no function) |
| `function_info` | `{ "addr"?: int, "name"?: str }` | function + blocks + xrefs (define exact DTO) |
| `xrefs_to` | `{ "addr": integer }` | `{ xrefs: [...] }` |
| `xrefs_from` | `{ "addr": integer }` | `{ xrefs: [...] }` |
| `search_strings` | `{ "query": str, "limit"?: integer }` | `{ strings: [{ addr, text }] }` substring match, default limit 50 cap 1000 |
| `search_bytes` | `{ "hex": str, "limit"?: integer }` | `{ matches: [addr] }` parse `"48 89 e5"` or `"4889e5"`, reject invalid hex with tool error, default limit 50 |
| `analyze` | `{}` | `{ functions: u64, xrefs: u64, blocks: u64 }` summary (runs analysis) |

Notes:

- Keep DTOs `@derive(std.Json)` in separate files by domain (e.g. `tools/session.blood`,
  `tools/disasm.blood`, `tools/analysis.blood`, `tools/search.blood`) to reduce future merge
  conflicts. You may refactor existing `tools.blood` into domain files; keep `handle_tool` as
  the single dispatcher in `tools.blood` (or move it if clearer).
- Validate limits/bounds; return `mcp.Tool.Result.error("...")` for bad args or missing open
  binary. Never trap on malformed args.
- All results bounded (instructions count, matches limit) to protect MCP clients and memory.

## Work items

1. Add `list_segments` using `img.segments`.
2. Add search tools using `img.strings` and `img.read_at`/`img.data` (search executable or all
   mapped sections; document scope; handle overlapping; return addresses).
3. Add disassembly/analysis tools based on engine APIs (or minimal placeholders using
   symbol-based functions until WS-1.3/1.4 merge; ensure final PR uses real APIs).
4. Add `tools_tests.blood`:
   - Drive `mcp.Session` directly: create catalog/session in test (or spawn build? spawning is
     awkward in `blood test` — prefer direct session + `feed` of JSON lines, then inspect
     `take_outbound()` bytes/text).
   - Test: initialize, `tools/list` includes all tool names; `tools/call open` on `/bin/ls`
     (with `provide { std.sys.Host }`? handle_tool uses Fs via needs — tests need Host) then
     `info`, `list_sections`, `hexdump`, `list_segments`, `search_strings`, `search_bytes`,
     `disassemble`, `list_functions`, `analyze`, `xrefs_to`. Assert errors are structured and
     no traps on invalid args (e.g. `seek` with wrong type, `open` missing path, `hexdump`
     with len 0).
   - Alternatively add a `test` that reads `/bin/ls` via engine directly and checks DTO
     formatting helpers if session feeding in tests is too heavy; at minimum cover arg
     validation and search/hex helpers.
5. Update catalog descriptions clearly (LLM-facing docs) and output/error conventions.

## Acceptance tests

- `blood test packages/cutter.mcp` (and full `blood test`) passes.
- Build binary and smoke-test over stdin:

```sh
mkdir -p dist && blood build cutter.mcp.main -o dist/cutter-mcp
printf '%s\n' \
 '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"t","version":"1"}}}' \
 '{"jsonrpc":"2.0","method":"notifications/initialized"}' \
 '{"jsonrpc":"2.0","id":2,"method":"tools/list","params":{}}' \
 '{"jsonrpc":"2.0","id":3,"method":"tools/call","params":{"name":"open","arguments":{"path":"/bin/ls"}}}' \
 '{"jsonrpc":"2.0","id":4,"method":"tools/call","params":{"name":"hexdump","arguments":{"len":16}}}' \
 | timeout 10 ./dist/cutter-mcp
```

- `blood check` passes.

## Out of scope

- HTTP/SSE transport, daemon mode, MCP resources/prompts (Wave 2), debugger tools, types/classes
  tools, decompiler.
