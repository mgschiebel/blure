# WS-2.15 — MCP tools: WASM names and archive listing

## Goal
Expose two more read-only tools: `wasm_names` (parse custom WASM name section from the open
WASM image) and `list_archive` (list entries of an `ar`/ZIP archive by path via the engine
archive parser, without requiring an open binary).

## Background / references
- `packages/engine/wasm_names.blood` (`parse_wasm_names`, `wasm_names(img)`, `WasmNames`
  fields), `packages/engine/archive.blood` (`parse_archive(bytes)`, `ArchiveEntry { name,
  offset, size, compressed_size, method, crc32 }`), `packages/blure.mcp/tools_extra.blood`/
  `tools.blood`/`catalog.blood`/`tools_tests.blood` patterns (path file tools like
  `search_flirt_sig`, `diff_file`; Fs provided by handle_tool? inspect signatures and add
  `needs` appropriately), README/ARCH counts/list.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.mcp/tools_extra.blood`
- `packages/blure.mcp/tools.blood`
- `packages/blure.mcp/catalog.blood`
- `packages/blure.mcp/tools_tests.blood`
- `README.md`
- `docs/ARCHITECTURE.md`
- NEW `docs/workstreams/WS-2.15-mcp-wave20-tools.md` (this brief)

Must not edit engine/TUI/protocol/handoff or other files. Do not weaken tests.

## Tools
1. `wasm_names` (no args): require open binary; if `img.info.format` is not `.Wasm` return
   error "not a WASM image" (or empty? prefer clear error document); call
   `engine.wasm_names(img)`; return JSON `{module, functions:[{index,name}], local_maps:[
   {name, locals:[{index,name}]}], types:[...], globals:[...]}` matching struct fields exactly
   (inspect names: may be tuples `(u32,str)` requiring array-of-pairs or object; choose object
   `{index,name}` JSON DTOs; local map field names inspect). Add schema/entry/dispatch.
2. `list_archive` args `{path: str}`: validate path non-empty <=4096; read file via
   `std.sys.Fs.read` (errors -> "cannot read archive: ..." or similar); `engine.parse_archive(
   data.view_of())`; `.None` -> error "not an archive (expected ar or zip)"; return JSON
   `{entries:[{name,offset,size,compressed_size,method,crc32}]}`. Works without open binary
   (read file path only); handle malformed/empty file, missing path; strict args.
Add one test in tools_tests.blood: `/bin/ls` or generated WASM? Existing tests include a
synthetic WASM file? Search tools_tests for minimal WASM/DEX; if a WASM fixture can be written
to /tmp/opencode or reuse existing helper bytes, test `wasm_names` on real WASM image (open temp
WASM with custom name section) and error path on `/bin/ls`; `list_archive` using
`tests/generate_corpus.py`? Simpler hand-build tiny ar bytes in test write to /tmp/opencode and
call list_archive (or zip via helper); also missing file/non-archive/invalid args. Assert keys.
Update README tool count 104 -> 106 and list; docs/ARCHITECTURE counts/rows. Run
`blood check && blood lint && blood test`, build binaries.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Archive extraction/decompression, WASM name application to symbols, mutating tools.
