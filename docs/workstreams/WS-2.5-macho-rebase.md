# WS-2.5 — Mach-O dyld rebase opcode stream parser

## Goal
Parse Mach-O dyld rebase info opcodes (`LC_DYLD_INFO`/`LC_DYLD_INFO_ONLY` rebase_off/
rebase_size) into bounded rebase entries, complementing bind stream and chained-fixups parsers.

## Background / references
- `packages/engine/macho_detail.blood`, `macho_bind.blood` (new bind opcode parser style —
  reuse same-namespace helpers if accessible), `macho.blood` loader, `macho_bind_tests.blood`
  synthetic load command fixture style; `docs/BLOOD_NOTES.md`.
- dyld rebase opcode constants: `REBASE_OPCODE_MASK` 0xF0, `REBASE_IMMEDIATE_MASK` 0x0F:
  DONE 0x00, SET_TYPE_IMM 0x10 (type 1 POINTER, 2 TEXT_ABSOLUTE32, 3 TEXT_PCREL32),
  SET_SEGMENT_AND_OFFSET_ULEB 0x20, ADD_ADDR_ULEB 0x30, ADD_ADDR_IMM_SCALED 0x40,
  DO_REBASE_IMM_TIMES 0x50, DO_REBASE_ULEB_TIMES 0x60, DO_REBASE_ADD_ADDR_ULEB 0x70,
  DO_REBASE_ULEB_TIMES_SKIPPING_ULEB 0x80.
- `LC_DYLD_INFO` fields: rebase_off/rebase_size then bind_off/bind_size etc.

## File scope
- NEW `packages/engine/macho_rebase.blood`
- NEW `packages/engine/macho_rebase_tests.blood`
- NEW `docs/workstreams/WS-2.5-macho-rebase.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct MachoRebase {
    pub segment_index: u64
    pub segment_offset: u64
    pub rebase_type: u8,     // 1/2/3
}

/// Parses a dyld rebase opcode stream at `data[offset..offset+size]`.
/// Malformed/truncated streams return partial entries; never traps; cap entries.
pub fn parse_rebase_stream(data: [u8], offset: u64, size: u64) -> Vec<MachoRebase>

/// Scans Mach-O 64 load commands in `img` for LC_DYLD_INFO(_ONLY) rebase stream and parses.
/// Non-Mach-O/missing/truncated returns empty.
pub fn macho_rebases(img: Image) -> Vec<MachoRebase>
```
State machine: track segment index, offset, type; emit entries per DO_REBASE* ops with correct
repetition/address advancement, overflow-safe math; cap counts (e.g. 65536) and repetitions
(`shortcut:` comment; avoid huge ULEB count loops by checking remaining stream/steps cap);
unknown opcode/DONE/truncation stop cleanly. `macho_rebases` scans load commands like
`macho_bind.blood`, reads rebase_off/size, validates file bounds, calls parser; document
fat-slice limitation. Tests mirror `macho_bind_tests`: every opcode family, repeated/skipping
rebase, negative/huge ULEB counts capped, truncated, unknown opcode, synthetic Mach-O load
commands, non-Mach-O empty, no traps.

## Work items
1. Bounded ULEB reader + rebase opcode state machine + caps.
2. Mach-O 64 load-command scan for rebase_off/size + parser dispatch.
3. Tests covering opcodes/caps/malformed/synthetic image as above, asserting fields and no traps.

## Acceptance tests
`packages/engine/macho_rebase_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Applying rebases to memory, bind/lazy/weak streams, segment name/VA resolution, MCP/TUI/loader.
