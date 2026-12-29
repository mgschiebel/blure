# WS-2.4 — DWARF address lookup helpers (line/function resolution)

## Goal
Combine the existing DWARF parsers into ergonomic address lookup helpers:
addr → source file path/line (`.debug_line` rows + directory/file tables) and addr →
enclosing function/compile unit (`.debug_info` units/functions + `.debug_aranges` where
available), plus a compact `DwarfLocationInfo` struct for MCP/TUI/decompiler use.

## Background / references
- Existing modules (read exact interfaces first):
  `packages/engine/dwarf.blood` (`debug_lines`, `DwarfLine { addr, file, line }`),
  `packages/engine/dwarf_line_files.blood` (`parse_line_tables`, `line_file_path`, units),
  `packages/engine/dwarf_info.blood` (`debug_info`, `DwarfUnit`, `DwarfFunction`),
  `packages/engine/dwarf_aranges.blood` (`debug_aranges`, `arange_offset_for`),
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_lookup.blood`
- NEW `packages/engine/dwarf_lookup_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-lookup.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DwarfAddrInfo {
    pub addr: u64,
    pub file: str,          // resolved path when available, or "" when unresolved
    pub file_index: u32,
    pub line: u32,          // 0 when no line row
    pub function: str,      // enclosing subprogram name, "" when unknown
    pub func_low_pc: u64,
    pub unit_name: str,     // compilation unit name (file), "" when unknown
}

/// Resolves line/file/function info for one address from the image's DWARF sections.
/// Finds the nearest preceding line row with addr <= target (equal or lower; document
/// handling of gaps/end_sequence), resolves file index via first line unit's file table when
/// available, and finds the function range containing addr preferring the innermost/smallest
/// range; empty fields when missing/malformed. Never traps; empty string default.
pub fn lookup_dwarf_addr(img: Image, addr: u64) -> DwarfAddrInfo

/// Batch lookups for a list of addresses (input order preserved; bounded count cap e.g. 65536
/// returning fewer/empty on overflow? document; simple loop reusing parsed sections to avoid
/// reparsing if practical; correctness first).
pub fn lookup_dwarf_addrs(img: Image, addrs: [u64]) -> Vec<DwarfAddrInfo>
```
Hint: `lookup_dwarf_addrs` can parse image sections once and run binary/linear searches; keep
it simple/bounded; tests small. Line row semantics: sort `debug_lines` by addr (or scan for
max addr <= target and addr < row.addr + 1? Handle duplicate addresses by last/lowest
documented; use row where row.addr <= target, pick highest addr; stop at end sequence already
removed by parser? inspect `debug.blood` rows; document). Function resolution: scan `debug_info`
units/functions for `low_pc <= addr && addr < high_pc`; if multiple pick smallest `high_pc -
low_pc` (innermost), tie lowest low_pc/name order; unit name from enclosing unit. File path:
use `dwarf_line_files` parser if unit file table available; otherwise file "" but keep
file_index; if `line_file_path` returns path use it. Caps/empty/non-ELF/no sections return
empty info with zeros/empty strings; no traps.

## Work items
1. Read existing DWARF modules; implement line lookup, function lookup, path resolution per
   contracts above; avoid unsafe indexing; deterministic sorting/tie-breaks.
2. Implement batch helper reusing parsed data.
3. Tests hand-build synthetic Images with `.debug_line` + `.debug_str`/line files + `.debug_info`
   + `.debug_aranges` and/or reuse existing test fixture byte builders (copy minimal arrays
   into this test file; do not edit other files): exact addr at row/function start, inside
   range, gap between rows/functions, multiple nested ranges (innermost selected), missing
   sections/files, malformed/truncated sections, batch order/cap, no traps. Assert all fields.

## Acceptance tests
`packages/engine/dwarf_lookup_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Evaluating DWARF expressions/locations per variable, inline frame handling, new section
parsers, MCP/TUI wiring.
