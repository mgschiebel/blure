# WS-2.10 — Thumb-2 32-bit instruction → ESIL lifter

## Goal
Lift decoded Thumb-2 (32-bit, 4-byte) instructions into ESIL expressions executable by
`engine.eval_esil`, complementing `arm_lift.blood` (which covers 16-bit Thumb and ARM32).

## Background / references
- `packages/engine/thumb2.blood` (`decode_thumb2`, `Instruction` format from Thumb-2
  decoder; read tests `thumb2_tests.blood` for exact mnemonic/operand strings: e.g. `movw
  r0, #0x1234`, `movt`, `addw/subw`, `ldr.w/str.w`, `push.w/pop.w`, bitfield ops,
  `b.w`/`bl` branches).
- `packages/engine/arm_lift.blood` (`lift_thumb` returns `.None` for 32-bit Thumb-2 unless
  implemented; `lift_arm`/`lift_thumb` styles/helpers; read but do not edit),
  `il.blood` (`IlState`, `eval_esil` caps), `x86_lift.blood` for memory byte loops/temp style.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds).

## File scope
- NEW `packages/engine/thumb2_lift.blood`
- NEW `packages/engine/thumb2_lift_tests.blood`
- NEW `docs/workstreams/WS-2.2-thumb2-lift.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one Thumb-2 instruction (16 or 32-bit decoded Instruction; 32-bit forms handled,
/// 16-bit may delegate or return .None documented) to ESIL for eval_esil.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_thumb2(insn: Instruction) -> Option<str>

/// Decodes and lifts one Thumb instruction at `addr` from `img` (`.Thumb` arch via
/// decode_thumb; `.None` otherwise/undecodable).
pub fn lift_thumb2_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact list/temp/endian policy):
- `movw`/`movt` (constant 16-bit into register; movt preserves low 16 bits and sets high 16:
  build shift/or sequence or error documented; movw sets full low 16 zero-extended),
  `addw`/`subw`, `add`/`sub` modified immediate where decoded (register/imm), `mov` wide?
- `ldr.w`/`str.w` (word/byte/halfword with `[base, #imm]` / register offsets; little-endian
  byte assembly via temp regs, token <=64, expression within VM step cap)
- `push.w`/`pop.w` / `ldm`/`stm` register lists if straightforward (rsp updates + memory
  writes/reads; else document `.None`)
- bitfield ops `sbfx/ubfx/bfi/bfc` and extensions `sxtb/sxth/uxtb/uxth` if implemented from
  operand strings (shifts/masks with ESIL `<< >> & |`, widths documented); or `.None` if too
  complex—but brief expects at least movw/movt/addw/subw/ldr.w/str.w and 2-3 bitfield ops.
- branches `b.w`/`bl` return `.None`; register names match Thumb decoder (`r0`-`r12`, `sp`,
  `lr`, `pc`).

## Work items
1. Read arm_lift.blood/thumb2_tests; implement bounded operand parser + ESIL builders shared
   within new file (do not import private helpers from arm_lift unless accessible; if
   accessible same namespace can reuse; verify).
2. Implement supported handlers with safe shifts/wrapping constants; `lift_thumb2_at` dispatch
   `.Thumb` only via `img.read_upto(addr,4)` + `decode_thumb` (which routes Thumb-2) then
   `lift_thumb2`; ensure size 2/4 handled.
3. Tests decode real Thumb-2 byte vectors from `thumb2_tests` (or hand-encode) via
   decode_thumb2/decode_thumb, lift, run `eval_esil` seeded state asserting registers/memory;
   unsupported branch/malformed operands -> `.None`; `lift_thumb2_at` synthetic Thumb Image.

## Acceptance tests
`packages/engine/thumb2_lift_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
VFP/NEON Thumb-2 lifting, branch/control-flow execution, IT block semantics, MCP/TUI/decompiler
integration.
