# WS-2.4 — DWARF `.debug_aranges` address-range parser

## Goal
Parse DWARF v2-4 `.debug_aranges` sections into bounded compilation-unit address ranges and
lookup helpers, matching `.debug_info` units to code ranges for quick addr → CU lookup.

## Background / references
- `.debug_aranges` format: concatenated sets; each set starts with `unit_length` (4-byte
  u32, reject 64-bit `0xffffffff`), `version` (u16, accept 2), `debug_info_offset` (offset
  size = 4 for v2-4 here; document), `address_size` (u8, 4 or 8), `segment_selector_size`
  (u8, usually 0; reject/skip if unsupported), then padding to align address entries to
  `2 * address_size` relative to set start, then `(address, length)` pairs terminated by
  `(0, 0)`.
- `packages/engine/dwarf_info.blood` (DWARF header/LEB helpers if visible in same namespace;
  otherwise local bounded helpers), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_aranges.blood`
- NEW `packages/engine/dwarf_aranges_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-aranges.md` (this brief)

Must not edit `dwarf.blood`/`dwarf_info.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct Arange {
    pub start: u64
    pub length: u64           // 0 in terminator is not emitted
}

@derive(Eq, Show)
pub struct ArangeSet {
    pub debug_info_offset: u32
    pub address_size: u8
    pub ranges: Vec<Arange>
}

/// Parses `.debug_aranges` bytes (little-endian; `le` supported or documented LE-only).
/// Malformed/truncated sets stop cleanly and return partial sets.
pub fn parse_debug_aranges(section: [u8], le: bool) -> Vec<ArangeSet>

/// Uses image section `.debug_aranges` if present; empty otherwise/non-ELF.
pub fn debug_aranges(img: Image) -> Vec<ArangeSet>

/// Finds first range covering `addr`; returns the set's `debug_info_offset` or `.None`.
pub fn arange_offset_for(set: Vec<ArangeSet>, addr: u64) -> Option<u32>
```
Explicit caps (`shortcut:` comment): max sets (e.g. 4096), max ranges per set (e.g. 65536),
set length must fit section; address+length overflow rejected/skipped; address_size other than
4/8 returns `.None`/stops set; segment_selector_size != 0 stops set (document). Padding bytes
can be non-zero; alignment calculation must be overflow-safe.

## Work items
1. Parse set header fields with endianness from `le`, validate version 2, unit_length bounds,
   debug_info_offset/address_size/segment_selector_size, compute header end and aligned first
   entry offset relative to set start (`align_up(header_end, 2*address_size)`); validate unit
   end.
2. Parse `(address, length)` pairs with width `address_size`; stop at (0,0) terminator or
   malformed/truncated; skip zero-length non-sentinel? Document rule (recommend keep non-zero
   length ranges only, stop on both zero); advance to next set exactly by unit_length.
3. `debug_aranges(img)` find section `.debug_aranges`, validate offset/size against `img.data`,
   pass `img.info.little_endian`.
4. `arange_offset_for` scans sets/ranges for covering range (start <= addr < start+length using
   subtraction to avoid overflow); returns debug_info_offset of first matching set.
5. Tests hand-build `.debug_aranges` bytes (LE and BE): single set header + padding + two
   ranges + terminator + trailing bytes; multiple sets; 4-byte and 8-byte address sizes;
   non-zero padding; truncated header/entries; bad version; segment_selector_size != 0;
   huge unit_length; zero-length; `debug_aranges` synthetic Image; `arange_offset_for` hits
   start/middle/end boundaries and misses; assert no traps.

## Acceptance tests
`packages/engine/dwarf_aranges_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DWARF64/version 5, segment selectors, linking addresses with `.debug_info` units beyond
offset lookup, MCP/TUI wiring.
