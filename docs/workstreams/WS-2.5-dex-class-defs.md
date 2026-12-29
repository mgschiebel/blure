# WS-2.5 — DEX class_def_item parser

## Goal
Parse DEX `class_def_item` entries from the class_defs table (header `class_defs_off/size`)
into bounded class definition records: class_idx, access flags, superclass_idx, interfaces_off,
source_file_idx, annotations_off, class_data_off, static_values_off; plus access-flag name
helpers.

## Background / references
- DEX header fields via `packages/engine/dex_header.blood` (`parse_dex_header`: class_defs_size/
  class_defs_off) or direct offsets consistent with it; `class_def_item` 32 bytes LE:
  class_idx u32, access_flags u32, superclass_idx u32 (0xffffffff none), interfaces_off u32,
  source_file_idx u32 (0xffffffff none), annotations_off u32, class_data_off u32,
  static_values_off u32. Access flags: ACC_PUBLIC 0x1, PRIVATE 0x2, PROTECTED 0x4, STATIC 0x8,
  FINAL 0x10, SYNCHRONIZED 0x20, VOLATILE 0x40, BRIDGE 0x40, TRANSIENT 0x80, VARARGS 0x80,
  NATIVE 0x100, INTERFACE 0x200, ABSTRACT 0x400, STRICT 0x800, SYNTHETIC 0x1000, ANNOTATION
  0x2000, ENUM 0x4000, CONSTRUCTOR 0x10000, DECLARED_SYNCHRONIZED 0x20000.
- `packages/engine/dex.blood` loader, `dex_header.blood`/`dex_map_list.blood` style;
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dex_class_defs.blood`
- NEW `packages/engine/dex_class_defs_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-class-defs.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DexClassDef {
    pub class_idx: u32,
    pub access_flags: u32,
    pub superclass_idx: Option<u32>,   // None when 0xffffffff; enum Option Copy? check compile
    pub interfaces_off: u32,
    pub source_file_idx: Option<u32>,  // None when 0xffffffff
    pub annotations_off: u32,
    pub class_data_off: u32,
    pub static_values_off: u32,
}

/// Parses all class_def entries from full DEX bytes using parse_dex_header for
/// class_defs_off/size; `.None` if header invalid or table out of bounds/overflow.
pub fn parse_dex_class_defs(data: [u8]) -> Option<Vec<DexClassDef>>

/// Convenience for Image (DEX data); None for non-DEX/invalid.
pub fn dex_class_defs(img: Image) -> Option<Vec<DexClassDef>>

/// Comma-separated canonical access flag names for a class_def flags value (ordered fixed
/// list; known bits + unknown fallback? Include unknown bits as "0x<hex>" documented; or
/// `access_flag_names(flags) -> Vec<str>` and `access_flags_string(flags)->str`).
pub fn dex_access_flag_names(flags: u32) -> Vec<str>
```
Caps: class_defs_size cap (e.g. 65536); validate `off + size*32 <= data.len()` overflow-safe;
actual size field from header (if size 0 -> empty vec valid); `class_idx` etc raw values; Option
`superclass_idx`/`source_file_idx` None on 0xFFFFFFFF (stock DEX no_index sentinel); preserve
order/duplicates; access flag names map both class/method/field shared bits; test flag combos
(none, PUBLIC+ABSTRACT+INTERFACE, ENUM, SYNTHETIC, CONSTRUCTOR, DECLARED_SYNCHRONIZED, unknown
bit e.g. 0x80000000 -> documented fallback). Tests hand-build minimal DEX header (0x70 bytes
with class_defs_size/off) + class_def table (0/1/multiple entries, option None sentinels,
max caps/truncated table/bad header/size overflow, non-DEX Image), flag name mapping; assert
fields/order/None/errors and no traps.

## Work items
1. Implement class_def parser + image helper using dex_header or direct header reads
   (document); overflow-safe bounds.
2. Implement access flag names/order/unknown handling.
3. Tests as above.

## Acceptance tests
`packages/engine/dex_class_defs_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Resolving class_idx/source_file_idx names via string/type tables, class_data/annotations
parsing, DEX loader integration, MCP/TUI.
