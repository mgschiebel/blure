# WS-2.4 — ELF note parsing (build-id / ABI notes)

## Goal
Expose ELF note entries found in loaded images as a standalone engine module: scan note
sections, decode `namesz`/`descsz`/`type` in the image's endianness, and return structured
`ElfNote` values plus the GNU build-id. Malformed or truncated note data stops parsing for
that section without trapping or reading out of bounds.

## Background / references
- ELF note format: `Elf32_Nhdr`/`Elf64_Nhdr` (three 4-byte words: namesz, descsz, type),
  followed by a NUL-terminated name padded to 4 bytes and a descriptor padded to 4 bytes.
- GNU build-id: note `name == "GNU"`, `type == 3` (`.note.gnu.build-id`).
- `SHT_NOTE` (7) sections; loaders in `packages/engine/bin.blood` map that to `kind == "NOTE"`.

## File scope
- `packages/engine/elf_notes.blood` (new)
- `packages/engine/elf_notes_tests.blood` (new)
- `docs/workstreams/WS-2.4-elf-notes.md` (this brief)

Not edited: `types.blood`, `bin.blood`, `elf32.blood`, MCP/TUI/status docs. Integration of the
module into loaders/tools happens in a follow-up workstream.

## Interfaces
```blood
@derive(Eq, Show)
pub struct ElfNote { pub name: str, pub kind: u32, pub desc: Vec<u8> }

pub fn parse_elf_notes(img: Image) -> Vec<ElfNote>
pub fn elf_build_id(img: Image) -> Option<Vec<u8>>
pub fn elf_build_id_hex(img: Image) -> Option<str>
```

Contract:
- Only `Elf64`/`Elf32` images are scanned; anything else yields an empty `Vec` / `.None`.
- A section is a note section when `kind == "NOTE"` or its name starts with `.note`.
- `offset`/`size` are read from the section table and bounds-checked against `img.data`;
  out-of-range sections are skipped.
- `name` has trailing NULs stripped and is decoded as UTF-8 (invalid bytes become `""`).
- Parsing stops at the first entry whose name or descriptor would exceed the section, so a
  truncated section yields the complete notes before the damage.
- Endianness comes from `info.little_endian`. The model has no "unknown" endianness state;
  loaders that cannot determine it leave the flag `false` (little-endian), which is the
  documented default behavior.
- `elf_build_id` returns the first `GNU`/type-3 descriptor; `.None` when absent (stripped
  binaries).

## Work items
1. Section scan/filter and bounds checks over `img.data`.
2. Note entry loop with name/desc 4-byte alignment and trailing-NUL trim.
3. Big-endian `u32` read helper selected by image endianness.
4. Build-id extraction and lowercase hex rendering.
5. Malformed-input handling: short header, overrunning name/desc, out-of-range section.

## Acceptance tests
`packages/engine/elf_notes_tests.blood`:
- Synthetic ELF64 little-endian note section with GNU build-id (20 bytes) and an ABI tag
  (type 1), plus hex rendering.
- Multiple note sections (one detected by `kind`, one by `.note` name, with a PROGBITS decoy)
  and multiple notes per section with odd name/desc lengths and padding.
- Synthetic big-endian ELF32 note section (same bytes rejected if read little-endian).
- Truncated header, descriptor overrun, and out-of-bounds section offset.
- Non-ELF (PE), empty and unknown images return no notes.
- Real `/bin/ls` under `provide { std.sys.Host }`: notes never trap; build-id and hex are
  consistent when present, absent cleanly when stripped.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`.

## Out of scope
Loader/TUI/MCP integration, note sections in PE/Mach-O/WASM, note pretty-printing, GNU
property notes interpretation, versioned symbols, DWARF.
