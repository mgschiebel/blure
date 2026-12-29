# WS-2.4 — DWARF expression evaluator foundation

## Goal
Parse and evaluate common DWARF v2-4 location expressions from `.debug_info` attributes
(`DW_AT_location`, frame base) into simple location/constant results, bounded and trap-free.

## Background / references
- DWARF expression operators: `DW_OP_addr` 0x03 (address), `DW_OP_deref` 0x06,
  `DW_OP_const1u/1s/2u/2s/4u/4s/8u/8s/u/s` 0x08..0x11, `DW_OP_dup` 0x12, `DW_OP_drop` 0x13,
  `DW_OP_over` 0x14, `DW_OP_pick` 0x15, `DW_OP_swap` 0x16, `DW_OP_rot` 0x17, `DW_OP_abs` 0x19,
  `DW_OP_neg` 0x1f, `DW_OP_not` 0x20, `DW_OP_plus_uconst` 0x23, `DW_OP_bra` 0x28,
  `DW_OP_eq/ge/gt/le/lt/ne` 0x29..0x2e, `DW_OP_skip` 0x2f, `DW_OP_lit0..lit31` 0x30..0x4f,
  `DW_OP_reg0..reg31` 0x50..0x6f, `DW_OP_breg0..breg31` 0x70..0x8f, `DW_OP_regx` 0x90,
  `DW_OP_fbreg` 0x91, `DW_OP_bregx` 0x92, `DW_OP_piece` 0x93, `DW_OP_nop` 0x96.
- `packages/engine/dwarf*.blood` for DWARF header/LEB style; `docs/BLOOD_NOTES.md`.
- Evaluation model: stack of i64, registers as { index -> value } optional map; no host
  memory access (deref returns error/unknown unless memory callback? Keep pure: `deref` is
  unsupported/unknown unless memory byte map passed? Simpler: pure evaluator supports
  arithmetic/constants/breg/fbreg/reg and reports final simple location; deref/bra/piece may
  return unknown/partial documented).

## File scope
- NEW `packages/engine/dwarf_expr.blood`
- NEW `packages/engine/dwarf_expr_tests.blood`
- NEW `docs/workstreams/WS-2.4-dwarf-expr.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum DwarfLocKind {
    Register      // reg index + signed offset (breg/reg/fbreg)
    Address       // absolute address from DW_OP_addr / stack result
    Constant      // constant value
    Unknown       // unsupported/deref/etc.
}

@derive(Copy, Eq, Show)
pub struct DwarfLocation {
    pub kind: DwarfLocKind
    pub reg: u64          // register index for Register kind; 0xFFFFFFFFFFFFFFFF if none
    pub value: i64        // offset for Register, address/constant value otherwise
}

/// Evaluates a DWARF expression byte sequence. `decode_regs` / `le` support optional
/// template: provide inputs `fbreg_base: i64`, `frame_base_reg: u64` (used for fbreg),
/// and `addr_size` (4/8). Evaluation state is pure; unsupported ops return Unknown partial
/// (documented) instead of trapping.
pub fn eval_dwarf_expr(expr: [u8], le: bool, addr_size: u64, fbreg_base: i64, frame_base_reg: u64) -> DwarfLocation
```
Also expose a simple `DwarfExprState`/step evaluator if useful; keep at least the above.
Bounds: max expression bytes (e.g. 4096), max steps/stack depth (e.g. 256) with loop guard
(`DW_OP_skip`/`bra` backwards bounded); ULEB/SLEB bounded; signed arithmetic operations must
avoid trapping on i64 overflow (use wrapping via u64 bit ops or checked early return
Unknown); shifts/div by zero guarded.

## Work items
1. Implement bounded ULEB/SLEB and sign-extension helpers; stack i64 ops with wrapping-safe
   add/sub/mul/neg/and/or/xor/not/comparisons; division/mod by zero -> Unknown.
2. Decode operators: literals/consts, `addr`, stack ops (`dup/drop/over/pick/swap/rot`),
   arithmetic, comparisons, `skip`/`bra` bounded jumps, `plus_uconst`, `reg*`/`breg*`/`regx`/
   `bregx`/`fbreg`, `nop`; `deref`/`piece`/unknown -> return/record Unknown per documented rule.
3. Final result classification: one stack item + provenance? Track whether top came from
   register+offset (`Register`), `DW_OP_addr`/computed non-register (`Address` or Constant:
   document rule e.g. only explicit addr => Address, others Constant), empty/unsupported =>
   Unknown; multiple stack items after piece => Unknown.
4. Tests hand-build expression bytes: `DW_OP_addr` 4/8 BE/LE; `lit0/lit31`; `const1u/s`/
   `const2/4/8`; `breg0 +7`; `bregx`; `fbreg -16` with base; `regx`; arithmetic `lit3, lit4, +`;
   `plus_uconst`; stack dup/swap/over/pick; comparisons + `bra`/`skip`; `lit, bra` forward/
   backward bounded; divide by zero; overlong/truncated LEB; cap exceed; unsupported/nop;
   assert location kind/reg/value and no traps.

## Acceptance tests
`packages/engine/dwarf_expr_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DWARF memory dereference/register context plumbing, `DW_OP_piece` composite locations,
DWARF v5 typed stack expressions, wiring into `dwarf_info`/MCP/TUI/decompiler.
