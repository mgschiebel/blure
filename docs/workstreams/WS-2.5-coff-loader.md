# WS-2.5 — COFF object loader

## Goal
Load COFF object files (x86-64/i386/ARM/AArch64/RISC-V/PPC machines) into the engine image
model: sections, symbols/imports (inline and string-table names), relocations, strings.

## File scope
- `packages/engine/coff.blood` (new), `coff_tests.blood` (new)
- `packages/engine/{types,bin}.blood`
- `docs/*`, `README.md`

## Work items
1. Conservative COFF detection (known machine, section count/table bounds, symbol table bounds).
2. Parse section headers (raw data offsets as addresses so `read_at` works; perms from section
   flags; CODE/DATA/BSS kinds) and create section segments.
3. Parse 18-byte symbol records with aux skipping; inline and string-table names; undefined
   symbols as imports; defined symbols addressed against their section raw base; storage class
   bind; function vs object kinds.
4. Parse 10-byte relocations per section; symbol index resolution; AMD64/i386/ARM64 kind names.
5. Scan non-executable section bytes for strings; map COFF machines to `Arch`/bits.
6. Tests build a minimal x86-64 object with .text/.rdata, short/long symbols, import, reloc and
   string; malformed inputs return unknown without trapping.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
COFF line numbers, debug sections/DWARF/PDB, COMDAT/weak semantics, bigobj format, section
grouping, exact PE-style virtual addresses.
