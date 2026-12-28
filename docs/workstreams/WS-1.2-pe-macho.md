# WS-1.2 — PE and Mach-O loaders

## Goal

Teach `engine.Image.from_bytes` to detect and load PE (PE32/PE32+) and Mach-O 64 binaries,
producing the same `Image` model fields (info, sections, segments, symbols, imports/exports,
strings, entry) so MCP/TUI tools work on them without format-specific code.

## Background / references

- `binfmt` already parses headers and some structures (inspect the package files):
  - `~/.cache/blood/v1/pkgs/*/pe.blood`: `parse_pe`, `rva_to_offset`, `section_for_rva`,
    `parse_imports`, `imported_dlls`, `PeSection`, `PeFile`.
  - `~/.cache/blood/v1/pkgs/*/macho64.blood`: `parse_macho64`, `fat_slices`, `pick_slice`,
    `linked_dylibs`, `defined_external_symbols`, `dyld_exported_symbols`, `segment_by_name`,
    `Mach64File`, `Section64`, `Segment64`.
- Existing loader and tests: `packages/engine/bin.blood`, `packages/engine/bin_tests.blood`.
- Upstream rizin: `../cutter/rizin/librz/bin/format/pe/` and `.../mach0/`.
- System samples: check `/usr/lib` or use synthetic byte fixtures; do not require a Windows PECL
  or macOS toolchain in tests. Keep fixtures tiny and constructed in Blood or committed as
  hex strings in tests.

## File scope

Own:

- `packages/engine/bin.blood` and new `packages/engine/bin/pe.blood`,
  `packages/engine/bin/macho.blood` (plus moving ELF glue if you split; coordinate with WS-1.1
  which may split `bin.blood` into `bin/elf.blood` — if both run in parallel, keep edits to
  `bin.blood` minimal and rebase carefully).
- `packages/engine/bin_tests.blood` and new `*_tests.blood` files in `packages/engine/`.
- `packages/engine/types.blood`: additive-only changes if needed.

Do not edit `cutter.mcp/**` or `cutter.tui/**`.

## Interfaces

- Detection in `Image.from_bytes`: ELF magic (existing), PE = `MZ` at 0 with valid `pe_offset`
  (`binfmt.pe_offset`), Mach-O 64 little-endian magic `0xFEEDFACF` (`CF FA ED FE` bytes) and
  fat Mach-O (`0xCAFEBABE` big-endian or `0xBEBAFECA`?) with slice selection if reasonable.
  Unknown magic → `.Unknown` image (no trap).
- `BinaryInfo`: format `.Pe` / `.MachO64`; arch map (PE machine x64=0x8664 → X86_64, arm64=0xAA64
  → AArch64; Mach-O CPU_TYPE_X86_64 / CPU_TYPE_ARM64); bits; little_endian; entry (PE
  AddressOfEntryPoint mapped as VA = ImageBase + RVA if applicable; Mach-O LC_MAIN entryoff
  mapped with image base — document what `entry` means: virtual address preferred); image_base.
- Sections: names, addr (VA preferred), size, offset (file offset if known), perms (read/write/
  exec from characteristics/flags), kind string (`PROGBITS`/`DATA`/`CODE` etc.).
- Segments: PE sections can be segments (or synthesize LOAD from image base/size); Mach-O
  `LC_SEGMENT_64` segments.
- Symbols: PE exports/imports; Mach-O symbols/exports from `binfmt` helpers or manual symtab
  parse (`Symtab`/`Dysymtab` structures in `binfmt.macho64`). Imports marked `import: true`.
- Strings: same ASCII scan as ELF over non-executable data sections (or section bytes).

## Work items

1. Implement PE loader using `binfmt.pe`:
   - Validate offsets with `binfmt.pe_offset`; parse header/sections.
   - Map sections with VA = ImageBase + VirtualAddress, perms from characteristics (readable/
     executable; writable via MEM_WRITE).
   - Imports: `binfmt.parse_imports` if usable (name + library); exports: parse PE export
     directory (or from `binfmt` if present) — otherwise leave exports empty and document TODO.
   - Entry point = ImageBase + AddressOfEntryPoint if section-mapped.
2. Implement Mach-O 64 loader using `binfmt.macho64`:
   - Handle fat binary by choosing x86-64 or arm64 slice (`fat_slices`/`pick_slice`).
   - Segments from load commands; sections with names; entry from LC_MAIN/`LC_UNIXTHREAD` if
     practical; linked dylibs → `needed_libs` only if `Image` has that field from WS-1.1 (do
     not block on it; use whatever exists at merge).
   - Symbols/exports/imports from `defined_external_symbols`/`dyld_exported_symbols` or symtab.
3. Strings scan for both formats (shared helper from ELF; avoid duplication).
4. Tests:
   - Synthetic incompletely-formed PE (MZ header only / bogus pe offset) returns `.Unknown` or
     empty sections without trapping.
   - Synthetic Mach-O 64 header/fat header malformed inputs do not trap.
   - If you can construct a minimal valid PE/Mach-O fixture in bytes, assert sections/symbols
     parse; otherwise add a test that skips gracefully? Prefer constructing tiny valid fixtures
     (PE: DOS header + PE header + one section; Mach-O: header + LC_SEGMENT_64 + section).
   - Real ELF tests still pass.
   - Add a fixture-based test file if helpful (commit small binary fixture only if necessary;
     prefer hex/byte arrays in Blood to keep the repo text-only).

## Acceptance tests

- `blood test packages/engine` passes with new PE/Mach-O fixture tests and malformed-input tests.
- `blood check` and both binary builds pass.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check packages/engine
blood test packages/engine
blood check
blood test
blood build cutter.mcp.main -o dist/cutter-mcp
blood build cutter.tui.main -o dist/cutter-tui
```

## Out of scope

- PE resources/relocs/CLR, Mach-O chained fixups/code signing details, fat multiple slices beyond
  picking one, 32-bit PE/Mach-O (PE32 parsing may be supported by binfmt but keep scope to
  basic PE32/PE32+ headers as available), DEX/COFF.
