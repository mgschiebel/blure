# WS-2.4 — DWARF `.debug_line` directory/file table parser

## Goal
Parse DWARF v2-4 `.debug_line` unit headers' include-directory and file-name tables with their
directories/mtime/size fields, enabling line-table file index resolution to readable paths
alongside the existing line-row parser.

## Background / references
- `packages/engine/dwarf.blood` (`DwarfLine { addr, file, line }`, `parse_debug_line`,
  `debug_lines`; line parser currently keeps numeric file indexes only).
- DWARF v2-4 line header: unit_length u32, version u16 (2..4), header_length, minimum_inst_len,
  max_ops_per_inst (v4), default_is_stmt, line_base, line_range, opcode_base, standard opcode
  lengths, include_directories (NUL-terminated strings, empty string terminates),
  file_names (NUL-terminated name, ULEB dir index, ULEB mtime, ULEB size, empty name terminates).
  DWARF v5 file tables are out of scope.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/dwarf_line_files.blood`
- NEW `packages/engine/dwarf_line_files_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-line-files.md` (this brief)

Must not edit `dwarf.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DwarfDir {
    pub index: u64       // 0 for compilation dir? DWARF v2 dirs are 1-based; document
    pub path: str
}

@derive(Copy, Eq, Show)
pub struct DwarfFileEntry {
    pub index: u64       // 1-based file index matching DwarfLine.file (document)
    pub name: str
    pub dir_index: u64
    pub mtime: u64
    pub size: u64
}

@derive(Eq, Show)
pub struct DwarfLineUnit {
    pub version: u16
    pub dirs: Vec<DwarfDir>
    pub files: Vec<DwarfFileEntry>
}

/// Parses headers of all concatenated DWARF v2-4 line units in `section`.
/// Malformed/truncated units stop cleanly; returns headers decoded so far.
pub fn parse_line_tables(section: [u8]) -> Vec<DwarfLineUnit>

/// Resolves unit/file indexes to a readable path: joins dir path + file name using POSIX
/// separators when file name is relative; returns file name alone when dir missing; `.None`
/// for out-of-range unit/file indexes.
pub fn line_file_path(units: Vec<DwarfLineUnit>, file_index: u64) -> Option<str>
```
For multiple units, `line_file_path` operates on the first unit or a documented index rule
(consider adding `unit_index` arg? Keep signature per brief; document first unit or add helper
`unit_line_file_path(unit: DwarfLineUnit, file_index: u64) -> Option<str>`). Provide both
helpers if useful; keep caps (max units 4096, max dirs/files per unit 65536, max string length
4096 with NUL reading; skip/stop on malformed tables; cap path join length).

## Work items
1. Iterate line units (32-bit unit_length, reject `0xffffffff`/64-bit, version 2..=4, header
   length bounds); skip past unit header length without needing to decode opcodes (still
   validate header length within unit).
2. Parse include directory table strings and file table entries with ULEB dir/mtime/size;
   clamp/stop on missing NUL/long strings/truncated ULEB/out-of-bounds reads; preserve empty
   tables gracefully.
3. Implement path joining (avoid double slash for absolute file names; handle empty dir path;
   cap output length; no host filesystem access); provide `unit_line_file_path` and
   `line_file_path` (documented unit selection).
4. Tests hand-build v2/v3/v4 line headers (v4 has max_ops_per_inst byte; v2/3 don't) with
   dirs/files and concatenated units; test absolute/relative file names, empty dir index,
   missing tables, truncated header/string/ULEB, long string, zero dirs/files; assert
   tables/paths/no traps.

## Acceptance tests
`packages/engine/dwarf_line_files_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DWARF v5, decoding line program rows (existing `dwarf.blood`), combining with line rows API
beyond path helper, MCP/TUI wiring.
