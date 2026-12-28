# WS-2.5 — DEX loader

## Goal
Load Dalvik Executable (DEX) files into the engine model: header validation, string/type/
method/class tables, method code item symbols, class symbols and synthetic sections/segment.

## File scope
- `packages/engine/dex.blood` (new), `dex_tests.blood` (new)
- `packages/engine/{types,bin}.blood`
- `docs/*`, `README.md`

## Work items
1. Detect `dex\n...\0` magic; validate header size/endian tag/file size; unknown on malformed.
2. Parse string_ids (ULEB length + MUTF-8 bytes), type_ids, method_ids and class_defs with
   bounds checks; emit extracted strings (`TextString`) and synthetic sections (`header`,
   `string_ids`, `type_ids`, `proto_ids`, `field_ids`, `method_ids`, `class_defs`, `data`).
3. Parse `class_data_item` field/method lists; for each direct/virtual method with a nonzero
   `code_off`, decode code_item header/`insns_size` and add a `Func` symbol named
   `Type->method` at `code_off` with estimated code-item size; add class `Object` symbols.
4. Add `BinFormat.Dex` / `Arch.Dalvik` names and format detection; one `DEX` whole-file segment.
5. Tests cover a synthetic DEX module (strings/tables/class_data/code_item), derived sections,
   symbols/functions, code bytes via `read_at`, and malformed inputs.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Dalvik bytecode decoding/analysis/emulation, MUTF-8 full decoding, annotations/debug info/
try-catch tables, field symbol decoding, OAT/ODEX/CDEX containers.
