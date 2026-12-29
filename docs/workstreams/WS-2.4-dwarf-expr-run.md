# WS-2.4 — Concrete DWARF expression evaluator (registers + memory)

## Goal
Add a concrete bounded DWARF expression executor that evaluates location/constant expressions
against provided register values and a byte memory map, including dereference and arithmetic,
returning the final stack result(s) — complementing the pure location classifier in
`dwarf_expr.blood`.

## Background / references
- `packages/engine/dwarf_expr.blood` (existing pure evaluator/classifier; read interfaces to
  avoid duplication/conflict; this new module evaluates with concrete state/memory),
  DWARF v2-4 expression ops (see `WS-2.4-dwarf-expr` brief for opcode table); `il.blood`
  state style for register/memory maps, `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dwarf_expr_run.blood`
- NEW `packages/engine/dwarf_expr_run_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-expr-run.md` (this brief)

Must not edit `dwarf_expr.blood` or other existing files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DwarfRunState {
    pub regs: Vec<(u64, u64)>,    // register index -> value
    pub memory: Vec<(u64, u8)>,   // sparse byte memory (unwritten reads 0? or error; document)
    pub frame_base: i64,          // for DW_OP_fbreg / call_frame_cfa
    pub fb_reg: u64,
    pub addr_size: u64,           // 4 or 8
    pub le: bool,
}

@derive(Eq, Show)
pub struct DwarfRunResult {
    pub stack: Vec<u64>,          // final stack bottom..top (bounded; normally 1 value)
    pub steps: u64,
    pub ok: bool,                 // false on unsupported/truncated/stack error; partial stack kept
}

/// Executes a DWARF expression with concrete registers/memory. Caps: max steps 4096, stack
/// depth 256, expr bytes 4096, memory cells 65536; unknown registers read 0; unwritten memory
/// reads 0 (document); deref reads `addr_size` little/big-endian bytes via memory; division by
/// zero/unsupported opcode/truncation stops with ok=false; branches bounded; never traps.
pub fn run_dwarf_expr(expr: [u8], state: DwarfRunState) -> DwarfRunResult
```
Ops to support (cover `dwarf_expr.blood` list): constants `lit0-31`, const1u/1s/2u/2s/4u/4s/
8u/8s/u/s, `addr`; stack `dup/drop/over/pick/swap/rot`; arithmetic/logic `abs/neg/not/and/or/
xor/plus/plus_uconst/minus/mul/div/mod/shl/shr/shra/shra?`/`eq/ge/gt/le/lt/ne`; `skip`/`bra`;
`reg*`/`breg*`/`regx`/`bregx`/`fbreg`; `deref` (and `deref_size` 0x94 if straightforward);
`nop`; `DW_OP_call_frame_cfa` 0x9c -> frame_base; unsupported (`piece`/addressx/etc) stops
ok=false with partial stack. Division/mod signed/unsigned semantics documented; shift guard;
use wrapping u64 arithmetic or checked behavior documented (no traps). `DW_OP_bra` pops
condition? DWARF spec: bra pops top-of-stack condition and branches if nonzero; `skip` signed
16-bit offset relative to next opcode; bounds/caps.

## Work items
1. Define state/result; implement bounded ULEB/SLEB; stack ops with overflow-safe arithmetic
   and shift/div guards; register/memory lookups; deref width/endianness.
2. Implement opcode loop with offset arithmetic, skip/bra bounded jumps/step caps; stop
   cleanly on errors with ok=false and current stack; no traps.
3. Tests hand-build expressions: constants all widths, signed/unsigned LEB, stack manipulations,
   arithmetic/comparisons, skip/bra loops, register/breg/fbreg/regx/bregx reads (provided and
   missing registers), deref 4/8-byte LE/BE from memory map/unwritten zeros, div/mod by zero,
   shl overflow shift, unsupported opcode, truncated operand, deep stack cap/step cap; assert
   stack/steps/ok and no traps.

## Acceptance tests
`packages/engine/dwarf_expr_run_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Integrating into `dwarf_info`/`dwarf_loclists` variable reconstruction, composite `DW_OP_piece`
locations, typed DWARF v5 expressions, MCP/TUI.
