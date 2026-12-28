# WS-2.4 — ELF32 loader

## Goal
Load little-endian ELF32 images into the engine model with format/arch detection, sections,
segments, symbols/imports, strings, REL/RELA relocations, `DT_NEEDED`/`DT_SONAME` and `PT_INTERP`.

## File scope
- `packages/engine/elf32.blood` (new)
- `packages/engine/bin.blood` (dispatch + ELF64 arch mapping)
- `packages/engine/types.blood` (add `BinFormat.Elf32`, arch variants)
- `packages/engine/formats_tests.blood`

## Work items
1. Detect ELF32 class 1 little-endian (`EI_DATA=1`) in `Image.from_bytes`; return an unknown image
   for truncated/unsupported-endian input.
2. Parse ELF32 headers, section headers, program headers with full bounds checks.
3. Map `e_machine`: 3 → x86, 40 → ARM, 243 → RISC-V (32), 8 → MIPS, 20 → PPC.
4. Parse symbols (`SHT_SYMTAB`/`SHT_DYNSYM`) with imports, relocation entries (`SHT_REL` 8-byte,
   `SHT_RELA` 12-byte) with symbol names, x86/ARM/RISC-V relocation kinds, and dynamic
   `DT_NEEDED`/`DT_SONAME` via `SHT_DYNAMIC` + linked string table.
5. Extract `PT_INTERP` and scan printable strings from non-executable `PROGBITS` sections.

## Acceptance tests
Synthetic ELF32 fixture covering sections/segments/symbols/imports/strings/relocs/needed/soname/
interp; arch mapping for ARM and RISC-V; malformed/truncated/big-endian inputs return unknown.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Dynamic linking resolution, versioned symbols/`DT_VERNEED`, notes/DWARF, big-endian ELF32,
ELF32 analysis/disassembly (follow-up architecture workstreams).
