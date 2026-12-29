# WS-2.5 — DEX code_item metadata + debug line lookup

## Goal
Parse DEX `code_item` headers (registers_size, ins_size, outs_size, tries_size,
debug_info_off, insns_size, insns offset/length) and resolve a code-unit address to a source
line/file by combining `code_item` layout with `debug_info_item` state (reusing existing
`dex_debug`/`dex_try` parsers where helpful), bounded and trap-free.

## Background / references
- `packages/engine/dex_debug.blood` (`parse_dex_debug_info`, `DexDebugInfo`, `DexLinePos`),
  `dex_try.blood` (`parse_dex_code_tries` style code_item parsing; read to reuse layout
  arithmetic), `dalvik.blood` instruction sizes if needed, `dex.blood` loader; `docs/BLOOD_NOTES.md`.
- DEX `code_item` layout: registers_size u16, ins_size u16, outs_size u16, tries_size u16,
  debug_info_off u32, insns_size u32, insns u16[insns_size], padding/try_items/catch handlers
  after instructions; debug_info_off is file offset into DEX data (or 0 = none).

## File scope
- NEW `packages/engine/dex_code_info.blood`
- NEW `packages/engine/dex_code_info_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-code-info.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DexCodeInfo {
    pub registers_size: u16,
    pub ins_size: u16,
    pub outs_size: u16,
    pub tries_size: u16,
    pub debug_info_off: u32,
    pub insns_size: u32,      // in 16-bit code units
    pub insns_offset: u64,    // byte offset where insns starts (relative to code_item start = 16)
    pub header_ok: bool,      // false for truncated/overflowing layout? document; simplest
                              // return None via function Result/Option or always struct + valid?
}

/// Parses code_item header from bytes starting at code_item start.
/// Returns `.None` for buffers shorter than 16 bytes; extra trailing bytes allowed. Never traps.
pub fn parse_dex_code_info(code_item: [u8]) -> Option<DexCodeInfo>

/// Resolves source line/file at a code-unit address within the method's instruction range,
/// using the item's debug_info_item bytes (passed separately, e.g. sliced from DEX file at
/// debug_info_off): selects last position with addr <= target_addr (document ties/gaps),
/// returns `(line, file_idx)` or `.None` when no positions cover target/no debug info.
pub fn dex_line_at(info: DexCodeInfo, debug_bytes: [u8], target_code_unit_addr: u32) -> Option<(u32, u32)>

/// Convenience: slice `code_item` fully from DEX bytes and parse header (validates 16-byte
/// header only; caller passes full code_item slice or bytes starting at it).
```
Use existing `parse_dex_debug_info` on debug_bytes to get positions; positions addr are code-unit
addresses from method start, matching target. Document units and gap semantics (if target
before first position or after last? recommend nearest preceding or None if no preceding;
gaps between positions: use last position <= target if within insns_size, document; test).
Caps/overflow: insns_size*2 overflow check? parse header just reads values; validate
`debug_info_off` non-zero in helper; helper `dex_line_at` caps positions via existing parser;
no traps.

## Work items
1. Parse code_item 16-byte header (LE u16/u32) with Option None on short buffer; compute
   insns_offset=16 and validate optional layout bounds helper if included.
2. Implement line lookup using `parse_dex_debug_info` positions (scan/select last addr <=
   target; return line/file_idx; handle no positions/target beyond insns_size? document/test).
3. Tests hand-build code_item bytes (header values, short/empty, max values), debug_info bytes
   from `dex_debug_tests` style (line_start, special opcodes producing positions, SET_FILE),
   lookup at exact position, between positions (gaps), before first, after last, file index
   changes, no debug bytes/empty, positions with line clamping; assert fields/option results
   and no traps.

## Acceptance tests
`packages/engine/dex_code_info_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DEX loader integration, local variable scopes/parameters output, try/catch integration,
MCP/TUI wiring.
