# WS-2.5 — Mach-O dyld bind opcode stream parser

## Goal
Parse Mach-O dyld bind info opcodes (`LC_DYLD_INFO`/`LC_DYLD_INFO_ONLY` bind_off/bind_size)
into bounded bind entries (bind symbol/type/original-type/addend to segment+offset), useful
for Mach-O detail beyond symbols and chained fixups.

## Background / references
- `packages/engine/macho.blood` (Mach-O 64 loader), `macho_detail.blood` (load command scanning/
  export trie/chained fixups style and helpers), `macho_detail_tests.blood` synthetic load
  command fixture style; `docs/BLOOD_NOTES.md`.
- dyld bind opcode stream constants (Mach-O <mach-o/loader.h>):
  `BIND_OPCODE_MASK` 0xF0, `BIND_IMMEDIATE_MASK` 0x0F; opcodes: DONE 0x00,
  SET_DYLIB_ORDINAL_IMM 0x10, SET_DYLIB_ORDINAL_ULEB 0x20, SET_DYLIB_SPECIAL_IMM 0x30,
  SET_SYMBOL_TRAILING_FLAGS_IMM 0x40 (nul string), SET_TYPE_IMM 0x50,
  SET_ADDEND_SLEB 0x60, SET_SEGMENT_AND_OFFSET_ULEB 0x70, ADD_ADDR_ULEB 0x80,
  DO_BIND 0x90, DO_BIND_ADD_ADDR_ULEB 0xA0, DO_BIND_ADD_ADDR_IMM_SCALED 0xB0,
  DO_BIND_ULEB_TIMES_SKIPPING_ULEB 0xC0.
- Bind type immediate: 1 POINTER, 2 TEXT_ABSOLUTE32, 3 TEXT_PCREL32; special dylib ordinal
  high nibble encoded negative/self/main/flat lookup (format numeric/name documented).
- `LC_DYLD_INFO` bind_off/bind_size are file offsets relative to Mach-O thin image file.

## File scope
- NEW `packages/engine/macho_bind.blood`
- NEW `packages/engine/macho_bind_tests.blood`
- NEW `docs/workstreams/WS-2.5-macho-bind.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct MachoBind {
    pub segment_index: u64,
    pub segment_offset: u64,  // offset within segment
    pub symbol: str,
    pub ordinal: i64,         // dylib ordinal (negative specials allowed)
    pub bind_type: u8,        // 1/2/3
    pub addend: i64,
}

/// Parses a dyld bind opcode stream starting at `data[offset..offset+size]`.
/// Malformed/truncated streams return partial entries; never traps; cap entries.
pub fn parse_bind_stream(data: [u8], offset: u64, size: u64) -> Vec<MachoBind>

/// Scans Mach-O 64 load commands in `img` for LC_DYLD_INFO(_ONLY) bind stream and parses.
/// Non-Mach-O/missing/truncated returns empty.
pub fn macho_binds(img: Image) -> Vec<MachoBind>
```
Use `macho_detail.blood` helpers if accessible, otherwise self-contained bounded load-command
scanner (avoid editing macho_detail). State machine: track segment index, offset, symbol,
flags, type, addend, ordinal; effective address = offset + (segment base? keep
segment_index+segment_offset per struct; document not resolved to VA), `ADD_ADDR_ULEB` adds to
offset; `DO_BIND*` emit entry at current offset then advance per opcode; `ULEB_TIMES` count
capped (document cap) and skip step; segment_index bounds not validated against load commands
unless segment count known (just numeric). Caps: max binds (e.g. 65536), max symbol length
(4096), max string bytes/stream traversal; ULEB/SLEB bounded; unknown opcode stops stream
cleanly (return entries so far). Never trap.

## Work items
1. Implement bounded ULEB/SLEB + NUL-terminated symbol reader.
2. Implement bind opcode state machine for all listed opcodes; handle
   DO_BIND_ADD_ADDR_ULEB/IMM_SCALED/ULEB_TIMES_SKIPPING_ULEB offset math overflow-safe; stop on
   DONE/truncation/unknown/cap.
3. Implement `macho_binds`: confirm `img.info.format is .MachO64`, scan load commands for
   LC_DYLD_INFO (0x22) / LC_DYLD_INFO_ONLY (0x80000022), read bind_off/bind_size fields
   (inspect exact load command layout: cmd u32, cmdsize u32, then rebase_off/size, bind_off/
   size, weak_bind_off/size, lazy_bind_off/size, export_off/size all u32), validate file
   bounds, call parser. Document fat/outer slice limitation.
4. Tests hand-build bind opcode streams for: immediate ordinal/symbol/type/segment+offset/
   do_bind, addend sleb negative, multiple binds with ADD_ADDR_ULEB/IMM_SCALED/ULEB_TIMES,
   lazy-like special ordinal negative, DONE termination, truncated ULEB/symbol/stream, unknown
   opcode, cap; synthetic Mach-O 64 with load commands containing LC_DYLD_INFO_ONLY bind
   stream; non-Mach-O empty; assert fields and no traps.

## Acceptance tests
`packages/engine/macho_bind_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Weak/lazy bind stream unioning into one list, rebase opcode stream, applying bind fixups to
memory, segment name mapping/VA conversion, MCP/TUI/loader wiring.
