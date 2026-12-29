# WS-2.5 — DEX debug_info_item state-machine parser

## Goal
Parse DEX `debug_info_item` byte streams into bounded address → source line / file / local
variable events, supporting later DWARF-like source mapping for DEX.

## Background / references
- DEX `debug_info_item` format: sequence of bytes terminated by `DBG_END_SEQUENCE` (0x00);
  ULEB128 parameters at start: `line_start`, `parameters_size`, then
  `parameters_size` ULEB `parameter_name_idx` (u32p); then state machine opcodes:
  `DBG_ADVANCE_PC` 0x01 (uleb addr_diff), `DBG_ADVANCE_LINE` 0x02 (sleb line_diff),
  `DBG_START_LOCAL` 0x03 (uleb reg, ulebp name_idx, ulebp type_idx),
  `DBG_START_LOCAL_EXTENDED` 0x04 (add ulebp sig_idx),
  `DBG_END_LOCAL` 0x05 (uleb reg), `DBG_RESTART_LOCAL` 0x06 (uleb reg),
  `DBG_SET_PROLOGUE_END` 0x07, `DBG_SET_EPILOGUE_BEGIN` 0x08, `DBG_SET_FILE` 0x09 (ulebp
  name_idx), special opcodes 0x0A..0xFF: addr += opcode - 0x0A; line += -4 + (opcode-0x0A)/15;
  line = max(line, 1).
- `packages/engine/dex.blood` loader, `packages/engine/dalvik.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dex_debug.blood`
- NEW `packages/engine/dex_debug_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-debug.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DexLinePos {
    pub addr: u32          // code-unit address (line-state address register)
    pub line: u32          // 1-based line (clamped >=1)
    pub file_idx: u32      // 0xFFFFFFFF when unset/no file index (document)
}

@derive(Eq, Show)
pub struct DexDebugInfo {
    pub line_start: u32
    pub parameters: Vec<u32>
    pub positions: Vec<DexLinePos>
    pub last_addr: u32
    pub last_line: u32
}

/// Parses one debug_info_item byte stream starting at `data[0]`.
/// Returns partial state on malformed/truncated streams; never traps.
pub fn parse_dex_debug_info(data: [u8]) -> DexDebugInfo
```
Address state is code-unit address (relative to `insns` start, as DEX defines); special
opcodes advance address and line and emit a position; explicit `DBG_ADVANCE_PC` + line updates
do not necessarily emit positions until special opcode or `DBG_END_SEQUENCE` (document policy:
emit position at each special opcode and at end sequence if state changed; tests assert chosen
behavior). Local variable events (`START_LOCAL`/`END_LOCAL` etc.) are parsed/validated for
bounds but not stored in this struct (document out of scope or optionally count); cap positions
(e.g. 65536 `shortcut:`), cap parameters, bound ULEB/SLEB reads (max 5 bytes), ignore trailing
bytes after END_SEQUENCE.

## Work items
1. Implement bounded ULEB128/SLEB128 readers with overlong/truncation handling.
2. Parse header (`line_start`, `parameters_size`, parameter name indices) with caps; handle
   empty stream/truncated header gracefully.
3. Execute state machine opcodes with register/line/address rules, including special opcode
   line/addr delta formula and line>=1 clamp; validate all operand reads; skip/reserve opcodes
   that are defined without extra operands (`SET_PROLOGUE_END`/`EPILOGUE_BEGIN`).
4. Handle unknown/reserved opcodes > 0x09 (all are special opcodes per spec) and
   END_SEQUENCE; stop on truncation with partial state. Track `last_addr`/`last_line`.
5. Tests hand-build debug_info byte streams: line_start/params; special opcode sequence
   emitting multiple positions; ADVANCE_PC/ADVANCE_LINE + clamp; SET_FILE; START_LOCAL/
   END_LOCAL/RESTART_LOCAL operand bytes skipping; END_SEQUENCE trailing bytes ignored;
   truncated operands/overlong ULEB; all-special opcodes range; assert positions/params/
   last fields and no traps.

## Acceptance tests
`packages/engine/dex_debug_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Resolving `name_idx`/`type_idx`/file names against DEX tables, local variable scopes output,
try/catch (separate module), DEX loader integration, MCP/TUI wiring.
