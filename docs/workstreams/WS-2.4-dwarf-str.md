# WS-2.4 — DWARF `.debug_str` / `.debug_line_str` string table helpers

## Goal
Add bounded DWARF string-table helpers for `.debug_str` and `.debug_line_str`: read a
NUL-terminated string at a byte offset, verify/validate bounded strings, and resolve
`DW_FORM_strp`/line-strp style offsets from loaded ELF images into `str`, with caching for
repeated lookups across many DIEs.

## Background / references
- `packages/engine/dwarf.blood`/`dwarf_info.blood` (DWARF parsing patterns, existing local
  string readers), `elf_notes.blood`/`elf_hash.blood` section lookup style, `types.blood`
  (`Image`); `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_str.blood`
- NEW `packages/engine/dwarf_str_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-str.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct StrResult {
    pub offset: u64,
    pub found: bool,       // false when offset OOB/unterminated/over cap
    pub text: str,         // decoded UTF-8 lossy? document (std.text.from_utf8_slice ?? "" or
                           // preserve valid UTF-8, empty on invalid; test)
    pub bytes_len: u64,    // string byte length excluding NUL
}

/// Reads a NUL-terminated string from table bytes starting at `offset`; bounds/caps
/// (e.g. max 65536 bytes, missing NUL within table -> found=false); never traps.
pub fn debug_str_at(table: [u8], offset: u64) -> StrResult

/// Returns the `.debug_str` section slice from `img` (offset/size validated against img.data)
/// or `.debug_line_str` when `line` is true; `.None` when absent/invalid/non-ELF.
pub fn dwarf_str_section(img: Image, line: bool) -> Option<Vec<u8>>

/// Convenience lookup in image `.debug_str`/`.debug_line_str`: returns `Option<str>` when
/// found; empty/invalid -> None; no caching here or add `DwarfStrTable` struct:
pub struct DwarfStrTable {
    pub bytes: Vec<u8>,
    pub entries: Vec<(u64, str)>,   // sorted/cache by offset for repeated lookups
}
pub fn DwarfStrTable.from_section(data: [u8]) -> DwarfStrTable // or from_image(img,line)->Option
pub fn DwarfStrTable.at(mut t: DwarfStrTable, offset: u64) -> Option<str> // caches resolved offset; cap entries
```
(Implement at least `debug_str_at`, section slice helper, and a simple cache table; adapt
names cleanly and document chose API in header; avoid overcomplication.)

## Work items
1. Implement `debug_str_at` with offset/size checks, linear NUL scan bounded by table len and
   max string cap (e.g. 65536), valid UTF-8 handling (`from_utf8_slice` fallback empty or lossy
   documented), bytes_len.
2. Section slice helper: find `.debug_str`/`.debug_line_str`, validate offset/size against
   `img.data`, return copy (bounded maybe cap 64 MiB; document).
3. Table struct cache: from_section/from_image, at() using cache or scan; cap cache entries
   (e.g. 65536) with documented behavior when cap reached (fall back to uncached read).
4. Tests synthetic tables: normal string at 0/middle, empty string (offset points to NUL),
   offset == len/out-of-bounds, missing NUL, long string cap, UTF-8 valid/invalid bytes,
   bytes_len; section helper with synthetic Image/absent/invalid bounds/non-ELF; cache
   repeated lookup/hits/different offsets/cap; assert no traps.

## Acceptance tests
`packages/engine/dwarf_str_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Integrating into `dwarf_info.blood` DIE parsing, compressed debug sections, MCP/TUI.
