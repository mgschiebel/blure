# WS-2.5 — WebAssembly custom `name` section parser

## Goal
Parse the WebAssembly custom `name` section (section id 0, custom name "name") into bounded
name maps: module name, function names by function index, local names by function/local index,
plus label/type/table/memory/global/data/elem names where straightforward.

## Background / references
- WASM name section spec: custom section payload starts with custom section name `"name"`
  (u32 LEB len + bytes), then subsections: id u8, payload_size u32 LEB, payload:
  - id 0 module name: name (LEB len + UTF-8 bytes)
  - id 1 function names: name_map = vec(nameassoc) count + (idx u32 leb, name)
  - id 2 local names: indirect_name_map = count + (funcidx, name_map)
  - id 3 label names (extended), 4 type names, 5 table names, 6 memory names, 7 global names,
    8 element segment names, 9 data segment names: name_map pattern (some variations; parse
    id 0/1/2 and generic map for 4/5/6/7/9 documented).
- `packages/engine/wasm.blood` loader (sections/strings, custom section naming), `wasm_code.blood`
  (`wasm_uleb32` private maybe accessible), `wasm_tests.blood` fixture builders; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/wasm_names.blood`
- NEW `packages/engine/wasm_names_tests.blood`
- NEW `docs/workstreams/WS-2.5-wasm-names.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct WasmFuncNames {
    pub name: str,
    pub locals: Vec<(u32, str)>,   // sorted/insertion? document and deterministic sort by index
}

@derive(Eq, Show)
pub struct WasmNames {
    pub module: str,
    pub functions: Vec<(u32, str)>,  // sorted by index, duplicates resolved first/documented
    pub local_maps: Vec<WasmFuncNames>, // sorted by func index
    pub types: Vec<(u32, str)>,
    pub globals: Vec<(u32, str)>,
    // add memories/tables/data/elem only if straightforward; document omitted subsections
}

/// Parses a `.wasm` binary module's custom "name" section (anywhere in module) into names.
/// Missing/malformed sections -> empty defaults, never traps; caps for entries/name lengths.
pub fn parse_wasm_names(wam_bytes: [u8]) -> WasmNames

/// Uses loaded WASM Image's raw data (same parse); empty for non-WASM/none.
pub fn wasm_names(img: Image) -> WasmNames
```
Bounds: section lengths via bounded u32 LEB (max 5 bytes, reject overflow), skip unknown
subsections safely, custom section name compare exact "name", names valid UTF-8 (from_utf8_slice
?? "" or sanitize; document), cap section count/names (e.g. 16384 entries, name 4096 bytes),
duplicate indices keep first/last documented. `parse_wasm_names` accepts full WASM module bytes
(including 8-byte magic+version) and scans sections to find custom name; malformed module header
returns empty. Tests hand-build WASM binaries with custom name section (module/function/local
/type/global names), multiple subsections/unknown subsection id, empty names, duplicate
indices, LEB multi-byte indices/length, malformed/truncated LEB/section, missing section,
custom non-name section ignored; assert struct fields/sorted order and no traps.

## Work items
1. Implement bounded LEB/name readers (or reuse existing private helpers if accessible),
   module section scan for custom name.
2. Parse name subsections id 0 module, id 1 function map, id 2 indirect local map, generic maps
   for types/globals (others optional/documented); caps/deterministic sorting.
3. Tests as above.

## Acceptance tests
`packages/engine/wasm_names_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Applying names to `Image.symbols`/WASM disassembly/loader, custom sections other than name,
MCP/TUI.
