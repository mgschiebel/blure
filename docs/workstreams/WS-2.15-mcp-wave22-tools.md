# WS-2.15 — MCP tools for DEX verification, WASM types, versioned ELF symbols

## Goal
Expose three recent engine helpers as MCP tools: `verify_dex` (integrity check of open DEX
image), `wasm_types` (function signatures/imports/exports of open WASM image), and
`list_versioned_symbols` (ELF symbols paired with GNU version labels).

## Background / references
- `packages/engine/dex_header.blood` (`verify_dex`, `DexVerify` fields; uses img.data),
  `packages/engine/wasm_types.blood` (`wasm_types(img)`, `WasmTypes` fields),
  `packages/engine/elf_versioned_symbols.blood` (`versioned_symbols(img)`,
  `VersionedSymbol` fields).
- `packages/blure.mcp/tools_extra.blood`/`tools.blood`/`catalog.blood`/`tools_tests.blood`
  style; README/ARCH counts/list. `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.mcp/tools_extra.blood`
- `packages/blure.mcp/tools.blood`
- `packages/blure.mcp/catalog.blood`
- `packages/blure.mcp/tools_tests.blood`
- `README.md`
- `docs/ARCHITECTURE.md`
- NEW `docs/workstreams/WS-2.15-mcp-wave22-tools.md` (this brief)

Must not edit engine/TUI/protocol/handoff or other files. Do not weaken tests.

## Tools (no-arg, require open binary; error "no binary open; call open first")
1. `verify_dex`: if img.info.format not `.Dex` return error "not a DEX image"; call
   `engine.verify_dex(img.data.view_of())`; return JSON `{header_ok, size_ok, checksum_ok,
   signature_ok}` (check exact DexVerify field names; add bools if needed).
2. `wasm_types`: if format not `.Wasm` error "not a WASM image"; call `engine.wasm_types(img)`;
   return JSON `{types:[{params,results}], func_type_indices:[u32],
   import_funcs:[{module,field,type_index}], export_funcs:[{name,index,type_index}]}` (check
   exact struct field names/types and Option<u32> null handling).
3. `list_versioned_symbols`: call `engine.versioned_symbols(img)`; return
   `{symbols:[{name,addr,size,import,version,version_index,hidden}]}`.
Add schemas/entries/dispatch and test in tools_tests.blood on /bin/ls: no-binary errors for
all 3, non-DEX/non-WASM errors for first two, list_versioned_symbols JSON keys on /bin/ls, and
a DEX/WASM fixture check if existing tools_tests fixtures make it easy (optional: write minimal
valid WASM/DEX bytes via existing helper patterns or skip non-empty and assert errors/keys).
Update README tool count 106 -> 109 and list; docs/ARCHITECTURE counts/rows. Run
`blood check && blood lint && blood test`, build binaries.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Archive/DEX annotation tools, mutating tools, protocol changes.
