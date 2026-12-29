# WS-2.4 — DWARF `.debug_ranges` / `.debug_rnglists` parser

## Goal
Parse DWARF non-contiguous address range lists: v2-4 `.debug_ranges` and basic v5
`.debug_rnglists` sections into bounded address range lists for DIE range attributes.

## Background / references
- DWARF v2-4 `.debug_ranges`: list of `(begin, end)` address-size pairs terminated by
  `(0, 0)`; base address selection entry `(0xffffffff..., base)` (largest address) sets base;
  ranges are base-relative when base set (base added to begin/end; 0 = first entry base?).
- DWARF v5 `.debug_rnglists`: header (unit_length, version=5, address_size,
  segment_selector_size, offset_entry_count, offset table u32/dwarf32 entries), then range
  lists at offsets containing entries: `DW_RLE_end_of_list` 0x00, `base_addressx` 0x01
  (uleb), `startx_endx` 0x02, `startx_length` 0x03, `offset_pair` 0x04 (uleb begin/end
  relative to base), `base_address` 0x05 (addr), `start_end` 0x06, `start_length` 0x07.
  Handle core five (end/offset_pair/base_address/start_end/start_length); addressx kinds
  unsupported -> stop list cleanly documented.
- `packages/engine/dwarf*.blood` for header/LEB style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_ranges.blood`
- NEW `packages/engine/dwarf_ranges_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-ranges.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct AddrRange { pub start: u64, pub end: u64 }

/// Parses DWARF v2-4 `.debug_ranges` bytes for one list starting at offset 0 (or `at`).
/// `address_size` 4 or 8; `base` initial base address (0 means no base until selection entry).
/// Malformed/truncated lists return ranges decoded so far; never traps.
pub fn parse_debug_ranges(data: [u8], at: u64, address_size: u64, base: u64, le: bool) -> Vec<AddrRange>

@derive(Eq, Show)
pub struct RngListUnit {
    pub offset: u32
    pub addr_size: u8,
    pub ranges: Vec<AddrRange>
}

/// Parses a v5 `.debug_rnglists` unit (header + offset table + all range lists at listed
/// offsets); unsupported entries stop that list cleanly.
pub fn parse_debug_rnglists(data: [u8], le: bool) -> Vec<RngListUnit>

/// Uses image `.debug_ranges` (v4, addr size from bits) / `.debug_rnglists` when present.
pub fn debug_ranges_sections(img: Image) -> Vec<AddrRange>
```
(Note syntax: fields without commas in Blood—use proper `pub addr_size: u8` etc.) Add helper
`range_contains(ranges, addr)` if useful. Bounds caps: max ranges per list (e.g. 65536),
max offset entries (e.g. 65536), validate offsets against section/unit end, address+base
overflow guarded, reject address_size other than 4/8, big-endian via `le`. For v2-4: base
selection entry uses max-address value (`0xffffffff` for 4-byte, `0xffffffffffffffff` for
8-byte) as begin sentinel; end holds new base; terminate on (0,0) (with base? spec: if base
chosen, (0,0) still terminator? Document precise rule and test).
For v5: unit_length 32-bit (reject 64-bit 0xffffffff), version 5, header + offset table;
each offset list is relative to unit start + header offset? DWARF v5 offsets are from start
of `.debug_rnglists` section; for single-unit in-memory buffer treat unit start 0 and document.
`debug_ranges_sections` returns ranges from `.debug_ranges` (if present, address size from
bits and base 0) or first unit of `.debug_rnglists`; empty if absent/non-ELF.

## Work items
1. Implement v2-4 list parser with base updates, pair termination, overflow-safe end checks,
   caps; support `at` offset within buffer.
2. Implement v5 rnglists unit/header/offset table/entries for listed ops with bounds/caps;
   unsupported RLE kinds stop list cleanly (partial ranges kept).
3. Implement image helper for section lookup and addr size.
4. Tests hand-build ranges bytes LE/BE: simple pairs, base selection + offsets, (0,0)
   terminator, 4/8 address sizes, truncated pair, huge/overflow pair, cap; v5 unit with offset
   table + multiple lists using start_end/start_length/offset_pair/base_address/end_of_list/
   unsupported kind; malformed headers/offsets; image helper synthetic; assert ranges and no
   traps.

## Acceptance tests
`packages/engine/dwarf_ranges_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DWARF v5 location list headers (`sec_offset`/`loclistx`), addressx/uleb-strp index resolution,
wiring into `dwarf_info` DIE `DW_AT_ranges`, MCP/TUI.
