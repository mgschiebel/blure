# WS-2.5 — Mach-O detail parsers (exports trie, chained fixups)

## Goal
Add standalone parsers over loaded Mach-O 64 images for dyld export tries and
`LC_DYLD_CHAINED_FIXUPS` chains, enabling Mach-O export/fixup detail without changing the
loader.

## Background / references
- `packages/engine/macho.blood` (thin/fat Mach-O 64 loader, sections/symbols/dylibs; tests in
  `formats_tests.blood` build minimal Mach-O headers).
- Mach-O load commands: `LC_DYLD_INFO`/`LC_DYLD_INFO_ONLY` (`0x22`/`0x80000022`) carry
  `export_off`/`export_size`; `LC_DYLD_CHAINED_FIXUPS` (`0x80000034`) points at a linkedit blob
  holding `dyld_chained_fixups_header` + imports + symbols + image starts.
- `docs/DECISIONS.md` (untrusted input), `docs/BLOOD_NOTES.md` (bounds checks, no `let mut`).

## File scope
- NEW `packages/engine/macho_detail.blood`
- NEW `packages/engine/macho_detail_tests.blood`
- NEW `docs/workstreams/WS-2.5-macho-detail.md` (this brief)

Must not edit `packages/engine/macho.blood`, other shared engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct MachoExport {
    pub name: str
    pub flags: u64
    pub addr: u64      // image-base-relative export address (trie offset value)
}

@derive(Copy, Eq, Show)
pub struct MachoFixup {
    pub addr: u64      // virtual address when image base + segment offset known, else chain offset
    pub target: u64    // import ordinal for bind-style chains, or rebase target, 0 when unknown
    pub bind: bool     // true for bind chains, false for rebase chains
    pub ordinal: u32   // import ordinal (bind) or 0
    pub segment: u32
    pub offset: u64    // in-segment offset of the fixup
}

/// Parses a dyld export trie starting at `data[offset..offset+size]`.
/// Malformed nodes stop cleanly and return exports decoded so far.
pub fn parse_export_trie(data: [u8], offset: u64, size: u64, base: u64) -> Vec<MachoExport>

/// Parses a chained-fixups blob (`data[offset..offset+size]`) and returns fixup entries.
pub fn parse_chained_fixups(data: [u8], offset: u64, size: u64) -> Vec<MachoFixup>

/// Scans the Mach-O 64 load commands in `img.data` and dispatches the two parsers above.
/// Non-Mach-O images return empty. Malformed load commands stop cleanly.
pub fn macho_exports(img: Image) -> Vec<MachoExport>
pub fn macho_fixups(img: Image) -> Vec<MachoFixup>
```
`MachoExport.addr` semantics (offset vs absolute) must be documented in the header comment and
tested; keep `base` applied only when the caller supplies a non-zero base.

## Work items
1. Scan Mach-O 64 thin load commands (`mach_header_64`: magic `0xfeedfacf` little-endian;
   reject/ignore big-endian if loader doesn't support it) with bounds checks; find
   `LC_DYLD_INFO(_ONLY)` export_off/export_size and `LC_DYLD_CHAINED_FIXUPS` dataoff/datasize.
2. Export trie (`parse_export_trie`): DFS/iterative walk with visited-node guard (or bounded
   node visits) so cycles/malformed terminal sizes cannot loop; node format: terminal-size
   ULEB, child count, terminal info (flags ULEB, address ULEB with `EXPORT_SYMBOL_FLAGS_REEXPORT`
   /`STUB_AND_RESOLVER` handling: reexport ordinal + import name skipped/recorded minimally),
   child edges (NUL-terminated label + child offset ULEB); build full names. Cap exports
   (`shortcut:` comment) and string length. Support base+offset accumulation.
3. Chained fixups (`parse_chained_fixups`): parse `dyld_chained_fixups_header`
   (fixups_version, starts_offset, imports_offset, symbols_offset, imports_count,
   imports_format, symbols_format), imports table formats 1/2/3 (lib ordinal, weak/import name
   offset; bounded 4/8/16-byte entries), symbol strings (NUL-bounded), `dyld_chained_starts_in_image`
   (seg_count + offsets), and `dyld_chained_starts_in_segment` (size, page_size, pointer_format,
   segment_offset, max_valid_pointer, page_count, page_start[]). Enumerate chain entries for
   common 64-bit pointer formats (DYLD_CHAINED_PTR_64 `2`, `DYLD_CHAINED_PTR_64_OFFSET` `6`,
   `DYLD_CHAINED_PTR_ARM64E` `1`/`7` treated safely) using the documented bit layouts: bind bit,
   next delta (stride 4), ordinal/target fields. Page-start values: `0` none, `0xFFFF` multi
   (handle by stopping/flagging rather than looping; `shortcut:` comment), else page offset/4.
   Stop on out-of-bounds next pointers/cycles/max steps; cap fixups.
4. `macho_exports`/`macho_fixups`: confirm `img.info.format is .MachO64` and use `img.data`
   (fat files: `img.data` is the thin slice after the loader; if not, document and return empty
   for fat outer headers). If export trie is absent but `__TEXT,__export_trie` section exists,
   skip it unless trivial to support; document limitation.
5. Tests build hand-crafted export trie byte arrays (simple leaf, nested children, reexport
   terminal, malformed/cyclic/truncated) and chained-fixups blobs (header + 1 segment with page
   starts, import table format 1 and 3, rebase and bind chain links, malformed page entries),
   plus synthetic Mach-O 64 image with load commands verifying `macho_exports`/`macho_fixups`.

## Acceptance tests
`packages/engine/macho_detail_tests.blood` covering item 5, with no traps.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Maker/rewriting fixups, applying relocations, fat-outer direct parsing, arm64e authenticated
pointer decoding beyond safe bit extraction, MCP/TUI/loader wiring.
