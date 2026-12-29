# WS-2.4 — ELF `.dynamic` table parser foundation

## Goal
Parse ELF dynamic section tags and string-bearing dynamic entries (NEEDED, RPATH, RUNPATH,
SONAME, auxiliary/filter names) from loaded ELF images into a bounded model.

## Background / references
- ELF64/ELF32 dynamic entry formats: `(d_tag: i64/word, d_val/d_ptr: u64/word)` array
  terminated by `DT_NULL` (0); tag constants: `DT_NEEDED` 1, `DT_PLTRELSZ` 2, `DT_PLTGOT` 3,
  `DT_HASH` 4, `DT_STRTAB` 5, `DT_SYMTAB` 6, `DT_RELA` 7, `DT_RELASZ` 8, `DT_RELAENT` 9,
  `DT_STRSZ` 10, `DT_SYMENT` 11, `DT_INIT` 12, `DT_FINI` 13, `DT_SONAME` 14, `DT_RPATH` 15,
  `DT_SYMBOLIC` 16, `DT_REL` 17, `DT_RELSZ` 18, `DT_RELENT` 19, `DT_PLTREL` 20,
  `DT_DEBUG` 21, `DT_TEXTREL` 22, `DT_JMPREL` 23, `DT_BIND_NOW` 24, `DT_INIT_ARRAY` 25,
  `DT_FINI_ARRAY` 26, `DT_INIT_ARRAYSZ` 27, `DT_FINI_ARRAYSZ` 28, `DT_RUNPATH` 29,
  `DT_FLAGS` 30, `DT_PREINIT_ARRAY` 32, `DT_PREINIT_ARRAYSZ` 33, `DT_GNU_HASH` 0x6ffffef5,
  `DT_VERSYM` 0x6ffffff0, `DT_VERNEED` 0x6ffffffe, `DT_VERNEEDNUM` 0x6fffffff.
- `packages/engine/elf_notes.blood` style for section scanning, `packages/engine/types.blood`
  (`Image`, sections, `little_endian`), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_dynamic.blood`
- NEW `packages/engine/elf_dynamic_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-dynamic.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DynamicEntry {
    pub tag: i64         // signed tag value normalized to i64 (handles 0x6ffffef5 etc.)
    pub val: u64
}

@derive(Eq, Show)
pub struct ElfDynamic {
    pub entries: Vec<DynamicEntry>
    pub needed: Vec<str>
    pub soname: str
    pub rpath: str
    pub runpath: str
}

/// Parses `.dynamic` from a loaded ELF64/ELF32 image using `img.data` and sections.
/// Returns empty result for non-ELF/missing section/malformed bytes without trapping.
pub fn parse_elf_dynamic(img: Image) -> ElfDynamic

/// Human-readable canonical tag name for known DT_* tags (unknown -> "DT_0x<hex>").
pub fn dynamic_tag_name(tag: i64) -> str
```
String resolution: determine entry width/size from `img.info.bits` (64-bit: 16-byte entries,
32-bit: 8-byte entries); locate string table as `.dynstr` section when present, else use
image bytes at `DT_STRTAB` via `img.section_at`/file offset mapping if straightforward (document
limitation if only `.dynstr` used). Validate string offsets against string table size and
NUL-terminate read with a cap (e.g. 4096 bytes). Stop at `DT_NULL` or malformed/truncated
entry; cap entries (`shortcut:` comment e.g. 4096).

## Work items
1. Locate section named `.dynamic` (also accept `SHT_DYNAMIC` kind if loader sets kind
   "DYNAMIC"; inspect existing ELF sections) and validate `offset/size` against `img.data`.
2. Parse entries with endianness from `img.info.little_endian`; stop at DT_NULL/truncation;
   collect all entries and de-duplicated NEEDED strings in order; capture SONAME/RPATH/RUNPATH
   (if multiple, keep first non-empty or join? document and test).
3. Resolve strings via `.dynstr` section bytes (bounded; missing section yields empty strings
   but entries still returned); guard offset arithmetic overflow.
4. `dynamic_tag_name` covers the common tags listed above; unknown formats as documented.
5. Tests build synthetic ELF images (Image structs with `.dynamic`/`.dynstr` sections and
   little/big-endian where straightforward): 64-bit and 32-bit entry arrays with NEEDED,
   SONAME, RPATH, RUNPATH, known/unknown tags, DT_NULL termination; empty/missing section,
   non-ELF format, truncated entries, bad string offsets, huge tag values; assert no traps.

## Acceptance tests
`packages/engine/elf_dynamic_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DT_DEBUG runtime relocation, `sh_link` header reading beyond section name, modifying ELF
loader outputs, MCP/TUI wiring.
