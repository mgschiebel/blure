# WS-2.5 — Mach-O lazy/weak bind stream helpers

## Goal
Parse Mach-O dyld lazy bind (`lazy_bind_off`/`lazy_bind_size`) and weak bind
(`weak_bind_off`/`weak_bind_size`) opcode streams from `LC_DYLD_INFO(_ONLY)`, reusing the
existing bind opcode parser style/helpers and exposing separate bounded results.

## Background / references
- `packages/engine/macho_bind.blood` (`parse_bind_stream`, `macho_binds`, `MachoBind`; read
  fully; lazy/weak streams use same bind opcode set, lazy typically one bind per DONE segment
  entry with SET_... + DO_BIND + DONE; weak binds have symbol with no dylib ordinal / special
  ordinal rules). Reuse `parse_bind_stream` if accessible (private same namespace? inspect;
  if private but same namespace/package can call; otherwise wrap or duplicate minimal helper).
- `macho_detail.blood` load-command scanning style; `LC_DYLD_INFO` fields: rebase_off,
  rebase_size, bind_off, bind_size, weak_bind_off, weak_bind_size, lazy_bind_off,
  lazy_bind_size, export_off, export_size (all u32 after cmd/cmdsize).
- `docs/BLOOD_NOTES.md` (bounds/caps/no `let mut`).

## File scope
- NEW `packages/engine/macho_bind_extra.blood`
- NEW `packages/engine/macho_bind_extra_tests.blood`
- NEW `docs/workstreams/WS-2.5-macho-lazy-weak-bind.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Parses a lazy bind opcode stream (multiple DONE-terminated entries allowed); returns
/// entries from all segments up to cap. Malformed/truncated -> partial entries, never traps.
pub fn parse_lazy_bind_stream(data: [u8], offset: u64, size: u64) -> Vec<MachoBind>

/// Parses a weak bind opcode stream (same opcodes; ordinal ignored/0 documented).
pub fn parse_weak_bind_stream(data: [u8], offset: u64, size: u64) -> Vec<MachoBind>

/// Scans Mach-O 64 load commands for LC_DYLD_INFO(_ONLY) lazy/weak bind offsets/sizes and
/// parses both; non-Mach-O/missing/truncated -> empty.
pub fn macho_lazy_binds(img: Image) -> Vec<MachoBind>
pub fn macho_weak_binds(img: Image) -> Vec<MachoBind>
```
Lazy stream nuance: entries end at DONE; continue after DONE to next entry within size if more
bytes (each entry resets state per dyld lazy bind semantics? Document: state resets at DONE;
skip zero padding; cap entries/bytes). Weak stream: usually single stream terminated by DONE;
ordinal may be special (SET_DYLIB_SPECIAL_IMM / default 0) — use existing parser semantics and
document. If existing `parse_bind_stream` stops at first DONE, lazy needs its own loop:
implement helper `parse_bind_stream_multi` or re-run slices by DONE; must handle empty/zeros
gracefully and cap iteration. Ensure no infinite loop on all-zero streams (skip zeros or stop
when no progress). Bounds/caps as in macho_bind.

## Work items
1. Inspect macho_bind.blood public/private API and reuse `parse_bind_stream` where valid;
   implement lazy multi-entry parsing (reset state after DONE, skip zeros, cap) and weak
   parsing with documented ordinal behavior.
2. Scan Mach-O 64 load commands for LC_DYLD_INFO/ONLY weak_bind/lazy_bind offsets/sizes;
   validate bounds; call parsers.
3. Tests hand-build lazy stream with two DONE-separated entries (symbol/segment/type/addend),
   zero padding, truncated entry, all-zero stream; weak stream with symbol/type/offset;
   synthetic Mach-O load command fixture(s) with LC_DYLD_INFO_ONLY weak/lazy fields; non-Mach-O
   empty; caps; assert entries/fields and no traps.

## Acceptance tests
`packages/engine/macho_bind_extra_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Combining bind/weak/lazy into one list, applying fixups, export/rebase streams, MCP/TUI/loader.
