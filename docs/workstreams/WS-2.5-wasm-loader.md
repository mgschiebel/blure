# WS-2.5 — WebAssembly (WASM) loader

## Goal
Load WASM binary modules into the engine image model: sections, imports, exports, code body
offsets, start function entry, module strings and one module segment, with format/arch reporting.

## File scope
- `packages/engine/wasm.blood` (new), `wasm_tests.blood` (new)
- `packages/engine/{types,bin}.blood`
- `docs/*`, `README.md`

## Work items
1. Detect `\0asm` version 1; reject bad/truncated headers and section payloads as unknown images.
2. Parse sections with bounds-checked LEB128 lengths; name custom sections (`custom:<name>`);
   create `Section`s with payload offset as address (so `Image.read_at` works).
3. Parse import section (module/field names, func/table/memory/global descriptors; function
   import count; import symbols), export section, start section and code section function body
   offsets/sizes; build defined function symbols from exports mapped to code body offsets, plus
   object symbols for memory/global exports; compute entry from start function when defined.
4. Scan strings from data/custom section payloads; add `BinFormat.Wasm`, `Arch.Wasm`, names,
   format detection and one `WASM` segment.
5. Tests build a minimal module (type/import/function/start/export/code/data/custom), assert
   format/arch/entry/code bytes/sections/symbols/functions/strings; malformed cases return
   unknown or partial images without trapping.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
WASM bytecode decoding/analysis/emulation, valtype/type signature model, data segment parsing
(exact active offsets), name-section subsection decoding, component model, wasm64.
