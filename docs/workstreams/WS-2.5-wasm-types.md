# WS-2.5 — WebAssembly type + import/export signature parser

## Goal
Parse WASM module type/import/export/function sections into typed signatures to complement
WASM loader metadata: function types (params/results), type indices per function, imported and
exported function signatures, and call_indirect type usage where straightforward.

## Background / references
- WASM binary sections: type section (id 1): vec(func_type) where func_type = 0x60 + vec(valtype)
  params + vec(valtype) results; import section (id 2): entries module/name/kind + desc (func
  typeidx, table, memory, global); function section (id 3): vec(typeidx); export section (id 7):
  entries name/kind/index; valtypes 0x7f i32, 0x7e i64, 0x7d f32, 0x7c f64, 0x70 funcref,
  0x6f externref (others formatted hex). ULEB lengths/counts bounded.
- `packages/engine/wasm.blood` loader (section scanning/name reading), `wasm_code.blood` LEB,
  `wasm_names.blood` style; `wasm_tests.blood` fixture builders; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/wasm_types.blood`
- NEW `packages/engine/wasm_types_tests.blood`
- NEW `docs/workstreams/WS-2.5-wasm-types.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct WasmFuncType {
    pub params: Vec<str>,       // valtype names "i32"/"i64"/"f32"/"f64"/"v128"/"funcref"/...
    pub results: Vec<str>,
}

@derive(Eq, Show)
pub struct WasmImportFunc {
    pub module: str,
    pub field: str,
    pub type_index: u32,
}

@derive(Eq, Show)
pub struct WasmExportFunc {
    pub name: str,
    pub index: u32,
    pub type_index: Option<u32>, // resolved via function section (defined funcs) or import
}

@derive(Eq, Show)
pub struct WasmTypes {
    pub types: Vec<WasmFuncType>,
    pub func_type_indices: Vec<u32>,       // defined function section type indices
    pub import_funcs: Vec<WasmImportFunc>,
    pub export_funcs: Vec<WasmExportFunc>,
}

/// Parses type/import/function/export sections from full WASM module bytes.
/// Malformed/truncated -> partial/empty per section; caps counts/strings; never traps.
pub fn parse_wasm_types(data: [u8]) -> WasmTypes

/// Uses loaded WASM image data; empty for non-WASM/absent sections.
pub fn wasm_types(img: Image) -> WasmTypes
```
Function index resolution for exports: imports (function kind) occupy indices 0..N-1, then
defined functions index N + i where i indexes func_type_indices; type_index = import_funcs[k]
.type_index or func_type_indices[i]; document; unknown index -> type_index None. Skip non-func
imports/exports while counting function imports only for func index space (non-func entries do not
consume function index; standard: imported funcs always first type import entries in order, but
import section may mix kinds; function index space counts func kind imports only; know index
assignment: function imports appear in import section order among func imports; okay). Reject
malformed 0x60 marker/valtype gracefully (stop section partial/document). Caps: types/funcs/
imports/exports 65536, params/results per type 1024, name/module 4096; LEB bounded max 5 bytes.
Tests hand-build WASM binaries for types with multiple params/results/i64/f64, func section
type indices, imported funcs + non-func import mixed, exports incl unknown index/non-func
export, empty/missing sections, truncated/overlong LEB, bad marker/valtype, caps; assert fields
and no traps.

## Work items
1. Implement bounded LEB/name/valtype/vec readers and section scanner (skip custom/other
   sections safely; iterate sections by id/length).
2. Parse type/import(function only)/function/export(function only) sections; resolve export
   type indices per declared index space; caps/deterministic.
3. Tests as above.

## Acceptance tests
`packages/engine/wasm_types_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
WASM validation/type checking, code section parsing/lifting, nameless custom sections,
MCP/TUI/loader symbol updates.
