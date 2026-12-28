# WS-1.1 — ELF64 deep metadata

## Goal

Extend the ELF64 loader in `packages/engine` so the engine has the metadata a reverse engineer
needs beyond the current sections/segments/basic symbols/strings: relocations, dynamic linking
facts, versioned symbol info (if practical), entry points, notes, section/segment names and
flags, and richer symbol classification (imports vs exports vs local defined). All parsing must
be bounds-checked and reject malformed images without traps.

## Background / references

- Existing loader: `packages/engine/bin.blood` (uses `binfmt.parse_elf64`, `section_bytes`,
  `vaddr_to_offset`, `section_name`).
- `binfmt` package docs: `blood show --docs binfmt.parse_elf64`; inspect
  `~/.cache/blood/v1/pkgs/*/elf64.blood` (helpers: `dynamic_info`, `glibc_needs`, `interp`,
  `elntry...`).
- Upstream rizin: `../cutter/rizin/librz/bin/format/elf/` (ELF spec behavior reference).
- ELF64 structures: `Elf64_Sym` (24 bytes), `Elf64_Rela` (24 bytes), `Elf64_Rel` (16 bytes),
  dynamic tags `DT_NEEDED`, `DT_SONAME`, `DT_RPATH`, `DT_RUNPATH`, `.gnu.version`/`.gnu.version_r`.

## File scope

Own:

- `packages/engine/bin.blood` (extend; keep existing public functions working)
- `packages/engine/bin_tests.blood`
- New files under `packages/engine/bin/` if you split the loader (e.g. `elf.blood`,
  `elf_symbols.blood`, `elf_relocs.blood`); update `bin.blood` accordingly.
- `packages/engine/types.blood`: **additive** changes only (new structs/fields/helpers; do not
  rename/remove existing fields).

Do not edit `packages/cutter.mcp/**` or `packages/cutter.tui/**`.

## Interfaces

Add to `engine` types (additive; keep names simple and documented):

- `Reloc { addr: u64, kind: str, symbol: str = "", addend: i64 = 0 }` (or similar).
- `Note` / `EntryPoint` if useful.
- `BinaryInfo` additions if needed (e.g. `interp: str = ""`, `soname: str = ""`; defaults keep
  existing constructors/tests compiling).
- `Image` additions: `relocs: Vec<Reloc>`, `needed_libs: Vec<str>`, etc. Keep `Image` construction
  in `unknown_image`/`elf_image` updated.
- Public helpers (e.g. `Image.relocs_at` if useful).

If you change `engine.Image` fields, update every constructor in the workspace that builds
`Image` (only `engine/bin.blood` currently) and fix all compiler errors in the workspace.
Coordinate type additions by appending fields with defaults where possible.

## Work items

1. Parse `.rela.dyn` / `.rela.plt` / `.rel` (SHT_RELA=4, SHT_REL=9) into `Vec<Reloc>` with
   r_offset, type name (x86-64: R_X86_64_RELATIVE=8, GLOB_DAT=6, JUMP_SLOT=7, ... at least map
   common ones; fallback numeric `"type_<n>"`), symbol name when r_info symbol index resolves
   through the section's linked symtab.
2. Parse dynamic section (`SHT_DYNAMIC=6` / `PT_DYNAMIC`): `DT_NEEDED` library names,
   `DT_SONAME`, `DT_RPATH`/`DT_RUNPATH`, interpreter (`.interp`). (`binfmt.dynamic_info` may
   cover some; reuse if it exposes it, otherwise implement with bounds checks.)
3. Symbol table correctness:
   - Parse `symtab`/`dynsym` respecting `sh_entsize` and bounds.
   - Skip empty names; keep undefined (`st_shndx == 0`) as imports; define exports as defined
     global/weak (not local); keep kind/bind/size.
   - Deduplicate if both symtab and dynsym carry the same symbol? Document the chosen policy
     (e.g. keep entries, or dedup defined by (name, addr)); tests should match.
4. Section/segment metadata: keep section names/kinds/perms; ensure segment names are useful
   (`LOAD`, `DYNAMIC`, `INTERP`, `NOTE`, `GNU_RELRO`, `GNU_STACK`, `PHDR`, `TLS`); skip zero-size
   sections only if that matches `readelf` expectations (document).
5. Strings scan: avoid scanning non-allocated debug/metadata sections if that creates noise;
   either scan allocated PROGBITS non-exec sections or filter out `.strtab`/`.dynstr`/`.comment`
   explicitly. Document policy; keep `min_len = 4`.
6. Malformed input tests: truncated ELF header, bogus section offsets/sizes, huge entsize,
   missing linked strtab, non-UTF8 names, empty file, 32-bit ELF (should be `.Unknown` with no
   trap). Use synthetic byte vectors and `assert` no traps.
7. Add real-file test against `/bin/ls`: verify `relocs.len() > 0`, `needed_libs` contains
   `libselinux.so.1` and/or `libc.so.6`, entry inside `.text`, symbols include `main` or
   `__libc_start_main` import, etc. Keep tests robust across Linux distros (avoid brittle exact
   counts; assert presence/relationships).

## Acceptance tests

- `blood test packages/engine` passes.
- New tests cover relocs, needed libs, symbol classification, malformed images.
- Existing tests still pass unchanged (or only strengthened).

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

- ELF32 (separate workstream), DWARF line decoding, PDB, dynamic reloc application, demangling.
- MCP/TUI tools exposing the new fields (WS-1.5 can add tools after this lands).
