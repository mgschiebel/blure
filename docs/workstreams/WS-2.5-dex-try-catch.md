# WS-2.5 — DEX try/catch handler parser foundation

## Goal
Parse DEX `try_item` and encoded catch handler lists from `code_item` bytes into bounded
try-range/catch-handler structures for exception-flow recovery.

## Background / references
- DEX `code_item`: registers_size u16, ins_size u16, outs_size u16, tries_size u16,
  debug_info_off u32, insns_size u32, insns u16[insns_size], optional padding u16 if
  tries_size != 0 and insns_size odd, then try_item[tries_size] (start_addr u32,
  insn_count u16, handler_off u16), then encoded_catch_handler_list.
- `encoded_catch_handler`: size SLEB128 (>=0 list size, <0 implies catch_all at end),
  then `size` pairs `(type_idx ULEB128, addr ULEB128)`, optionally catch_all_addr ULEB128.
- `packages/engine/dalvik.blood` new decoder (instruction sizes/units), `packages/engine/dex.blood`
  loader; `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/dex_try.blood`
- NEW `packages/engine/dex_try_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-try-catch.md` (this brief)

Must not edit `dex.blood`, `dalvik.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DexCatchHandler {
    pub type_idx: u32       // 0xFFFFFFFF sentinel for catch-all? document; or omit from typed list
    pub addr: u32
}

@derive(Eq, Show)
pub struct DexCatch {
    pub handlers: Vec<DexCatchHandler>
    pub catch_all: Option<u32>
}

@derive(Eq, Show)
pub struct DexTryItem {
    pub start_addr: u32      // code-unit address
    pub insn_count: u16
    pub handler_offset: u16
    pub catch: Option<DexCatch>  // None when offset invalid/unparseable
}

/// Parses try/catch data from a full `code_item` byte buffer (starting at the first
/// header byte). Returns empty when tries_size==0 or malformed; never traps.
pub fn parse_dex_code_tries(code_item: [u8]) -> Vec<DexTryItem>

/// Given a decoded `insns_size`/header slice helper if useful; or expose
/// parse encoded catch handler list at absolute offset (document offsets) if needed.
pub fn parse_dex_catch_handler_list(code_item: [u8], offset: u64) -> Vec<DexCatch>
```
Keep `DexCatchHandler.type_idx` as the encoded type index; represent catch-all via
`DexCatch.catch_all`, and do not put sentinel entries in `handlers`. Handle encoded
handler list offsets as relative to the start of the encoded_catch_handler_list (per DEX
spec), validated against buffer bounds. All ULEB/SLEB reads bounded (max 5 bytes), addresses
converted to u64 for arithmetic to avoid overflow.

## Work items
1. Parse code_item header: verify `tries_size`, `insns_size`, compute instruction byte length
   and padding (odd insns_size + tries_size != 0), locate try_item array offset and
   catch-handler-list offset with overflow-safe checks.
2. Parse try_item list: start_addr/insn_count/handler_off with bounds; cap tries (e.g. 65535
   naturally / `shortcut:` explicit max 65535).
3. Parse encoded_catch_handler_list: count ULEB, each handler at its relative offset
   (`handler_list_start + handler_off`), SLEB size (negative => catch_all; abs size bounded),
   pairs (type_idx ULEB, addr ULEB), optional catch_all_addr; cap handlers/pairs; malformed
   offset returns `catch: None` for that item or stops cleanly.
4. Provide shared bounded LEB helper (private) and clear error/stop semantics; never trap on
   arbitrary bytes.
5. Tests hand-build minimal code_item byte arrays: no tries, one try with typed handlers +
   catch-all, negative size handlers, odd insns_size padding path, multiple tries sharing
   handlers, malformed offsets/truncated LEB/oversized handler count, short buffer; assert
   try items, handler type indices/addrs, catch_all, and no traps.

## Acceptance tests
`packages/engine/dex_try_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DEX loader integration/decoding instructions, debug info, DEX writers, MCP/TUI/analysis wiring.
