# WS-2.4 — DWARF `.debug_loc` / `.debug_loclists` parser

## Goal
Parse DWARF v2-4 `.debug_loc` location lists and basic v5 `.debug_loclists` location list
tables into bounded `(start,end,expr)` location entries (with base-address tracking),
complementing DWARF size/range/expression parsers.

## Background / references
- DWARF v2-4 `.debug_loc`: sequence of entries `(begin, end, expr_len u16, expr bytes)` with
  address-size width (4/8); base address selection entry `(max_addr, base)` updates base;
  end-of-list `(0,0)`; entries with begin==end? skip terminators carefully; list offset often
  points mid-section; provide parse at offset until (0,0).
- DWARF v5 `.debug_loclists`: header unit_length/version=5/address_size/segment_selector_size/
  offset_entry_count, offset table (DWARF32 entries), lists with entries:
  `DW_LLE_end_of_list` 0x00, `base_addressx` 0x01, `startx_endx` 0x02, `startx_length` 0x03,
  `offset_pair` 0x04, `default_location` 0x05, `base_address` 0x06, `start_end` 0x07,
  `start_length` 0x08; each location description is ULEB length + expression bytes (except
  offset_pair uses base+offset pairs + expr? offsets and expr length differences per spec:
  offset_pair has uleb start/end offsets then uleb expr len + expr; start_end has addr start/end
  then uleb len + expr; start_length has addr start + uleb length + uleb len + expr;
  default_location has uleb len + expr; base_address is addr).
- `packages/engine/dwarf_expr.blood` (expression eval; this module just slices bytes),
  `dwarf_ranges.blood` style for v4 base/terminators, `dwarf_info` style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_loclists.blood`
- NEW `packages/engine/dwarf_loclists_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-loclists.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DwarfLocEntry {
    pub start: u64,
    pub end: u64,          // end = start + length resolved for *_length forms
    pub expr: Vec<u8>,     // raw expression bytes (bounded copy)
    pub is_default: bool,  // true for v5 default_location (start/end = 0)
}

/// Parses a DWARF v2-4 location list starting at `at` until (0,0) terminator.
/// Base selection (max address) updates base added to begin/end; malformed/truncated -> partial.
pub fn parse_debug_loc(data: [u8], at: u64, address_size: u64, base: u64, le: bool) -> Vec<DwarfLocEntry>

/// Parses v5 `.debug_loclists` units/offset table/lists (basic ops listed in brief).
pub fn parse_debug_loclists(data: [u8], le: bool) -> Vec<Vec<DwarfLocEntry>> // per offset-table entry; document

/// Uses image `.debug_loc` (v2-4, address size from bits) or first `.debug_loclists` unit
/// lists when present; empty otherwise.
pub fn debug_locations_sections(img: Image) -> Vec<DwarfLocEntry>
```
Caps: max entries per list (e.g. 65536), max expr bytes per entry (e.g. 4096), max lists/offset
entries, total bytes; guard address+base overflow (skip/clamp documented); segment selector
size !=0 stops; unsupported LLE/addressx stop cleanly with partial; never trap.

## Work items
1. Implement v2-4 parser with base updates, (0,0) termination, expression length bounds, caps.
2. Implement v5 loclists header/offset table/list parser for listed ops; unsupported ops stop
   that list cleanly; map per-offset lists.
3. Implement image section helper.
4. Tests hand-build v2-4 lists LE/BE 4/8 address size: simple entries, base selection,
   end-of-list, truncated expr/len, zero-length, max caps; v5 unit with offset table + multiple
   lists for start_end/start_length/offset_pair/default_location/base_address/end/unsupported;
   malformed headers/offsets/expr len; synthetic image; assert entries/exprs/flags and no traps.

## Acceptance tests
`packages/engine/dwarf_loclists_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Evaluating expressions (dwarf_expr covers), .debug_info DW_AT_location linkage, DWARF64/v5
addressx/uleb-strp resolution, MCP/TUI.
