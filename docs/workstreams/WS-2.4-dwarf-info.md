# WS-2.4 — DWARF `.debug_abbrev`/`.debug_info` function parser

## Goal
Parse DWARF v2-4 `.debug_abbrev` and `.debug_info` sections into bounded compilation-unit and
function/subprogram DIEs with names and address ranges, complementing the `.debug_line` parser.

## Background / references
- DWARF v2-4 DIE/abbreviation format: `DW_TAG_compile_unit` (0x11), `DW_TAG_subprogram`
  (0x2e), attributes `DW_AT_name` (0x03, strp/string), `DW_AT_low_pc` (0x11, addr),
  `DW_AT_high_pc` (0x12, addr or constant offset), `DW_AT_decl_file` (0x3a),
  `DW_AT_decl_line` (0x3b), `DW_AT_external` (0x3f), `DW_AT_specification`/`abstract_origin`
  not required; forms addr/block/string/strp/data1/2/4/8/flag/ref1/2/4/udata/leb/sdata/sec_offset.
- `packages/engine/dwarf.blood` (existing line-table parser; reuse private LEB/string helpers if
  visible in same `engine` namespace, otherwise write local ones).
- `docs/BLOOD_NOTES.md` (bounds checks, no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/dwarf_info.blood`
- NEW `packages/engine/dwarf_info_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-info.md` (this brief)

Must not edit `dwarf.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DwarfFunction {
    pub name: str
    pub low_pc: u64
    pub high_pc: u64       // absolute end address (if high_pc <= low_pc, treat as size offset
                           // per DWARF rules and document)
    pub decl_file: u64
    pub decl_line: u64
    pub external: bool
}

@derive(Eq, Show)
pub struct DwarfUnit {
    pub name: str
    pub low_pc: u64
    pub high_pc: u64
    pub functions: Vec<DwarfFunction>
}

/// Parses `.debug_abbrev` and `.debug_info` bytes into bounded units/functions.
/// `le` selects little/big endian. Malformed/truncated input returns partial results.
pub fn parse_debug_info(abbrev: [u8], info: [u8], le: bool) -> Vec<DwarfUnit>

/// Uses image sections `.debug_abbrev`, `.debug_info`, `.debug_str` (when present)
/// to parse units/functions; empty when sections are missing/non-ELF.
pub fn debug_info(img: Image) -> Vec<DwarfUnit>
```
Support string forms `DW_FORM_string` and `DW_FORM_strp` (index into `.debug_str` provided
via an internal helper; `parse_debug_info` can leave strp names empty if no str table is
available, and `debug_info` resolves them from the image's `.debug_str` section). Document
this clearly in the header.

## Work items
1. Parse `.debug_abbrev`: sequence of abbreviation tables per offset (ULEB code; code 0 ends
   table; tag ULEB; has_children byte; attribute list `(name ULEB, form ULEB)` terminated by
   (0,0)); build bounded lookup map/list.
2. Parse `.debug_info`: iterate compilation units (32-bit unit_length, reject 64-bit
   `0xffffffff`, version 2..=4, abbrev_offset, address_size 4/8), read DIE tree with
   abbrev lookup; skip children recursively/iteratively with depth cap; collect compile-unit
   name/low_pc/high_pc and subprogram DIEs (including inlined/nested DIEs up to cap), resolving
   attribute forms above with explicit bounds checks, LEB128 caps, string caps.
3. Apply DWARF `high_pc`: if form is address, absolute; if constant form (data1/2/4/8/udata),
   interpret as size added to low_pc; guard overflow. Skip DIEs with missing low_pc/name
   gracefully or include with empty name/low_pc 0 per documented rule.
4. `debug_info(img)`: locate `.debug_info`, `.debug_abbrev`, `.debug_str` sections, validate
   `offset/size` against `img.data`, call parser with `img.info.little_endian`, resolve strp
   names via `.debug_str` bytes (bounded NUL-reading).
5. Caps: maximum units, DIEs, attributes, string length, nesting depth with `shortcut:`
   comments; malformed/truncated/cyclic abbrev offsets or oversized lengths stop cleanly.
6. Tests hand-build abbrev+info byte sequences for v2/v4 little-endian: a compile unit with
   one subprogram using strp name and address high_pc, one with string name and constant-size
   high_pc, nested DIE skipping, v2 vs v4 header address_size differences, malformed cases
   (bad version, truncated DIE, bad abbrev code/form, huge length, overlong LEB) and
   `debug_info` on a synthetic `Image` with `.debug_*` sections + `.debug_str`.

## Acceptance tests
`packages/engine/dwarf_info_tests.blood` covering item 6 without traps.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DWARF v5, other forms beyond listed, type DIE reconstruction, `.debug_line` linkage,
big-endian testing beyond `le` plumbing, MCP/TUI wiring.
