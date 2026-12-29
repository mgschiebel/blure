# WS-2.10 — RISC-V instruction → ESIL lifter foundation

## Goal
Lift decoded RISC-V RV32I/RV64I/RVC instructions into ESIL expressions executable by
`engine.eval_esil`, completing the lifter set alongside x86-64, AArch64 and ARM.

## Background / references
- `packages/engine/riscv.blood` (`decode_riscv32`, `decode_riscv64`, `Instruction` operand
  style `a0`, `0x8(sp)`, immediates hex; `riscv_c.blood` compressed decode).
- `packages/engine/il.blood` (`IlState`, `eval_esil`, caps), `x86_lift.blood`,
  `aarch64_lift.blood`, `arm_lift.blood` for style/tests.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/riscv_lift.blood`
- NEW `packages/engine/riscv_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-riscv-lift.md` (this brief)

Must not edit `riscv.blood`/`riscv_c.blood`/`riscv_fp.blood`, other existing engine files,
MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded RISC-V instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_riscv(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img` (Riscv32/Riscv64, including
/// compressed instructions via decode_riscv32/64); `.None` when undecodable/unsupported.
pub fn lift_riscv_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact covered list + width policy in header):
- immediate/upper: `lui`, `auipc` (as constant/PC expression), `addi`, `addiw`, `slti`,
  `sltiu`, `xori`, `ori`, `andi`, `slli`, `srli`, `srai` (RV64 shifts too), `li` only if
  decoder emits it
- register ALU: `add`, `sub`, `addw`, `subw`, `sll`, `srl`, `sra`, `sllw`, `srlw`, `sraw`,
  `slt`, `sltu`, `xor`, `or`, `and`, `lui`
- loads/stores: `lb`/`lbu`/`lh`/`lhu`/`lw`/`lwu`/`ld`, `sb`/`sh`/`sw`/`sd` with `off(base)`
  memory operand; implement width-correct reads/writes via documented byte/word ESIL helper
  sequences (using temp regs if needed, keep tokens <= MAX_IL_TOKEN 64, expressions within VM
  step cap); sign/zero extension for sub-word loads
- compressed common forms decoded by `decode_riscv_c`: `c.li`/`c.addi`/`c.mv`/`c.add`/
  `c.lw`/`c.sw`/`c.ld`/`c.sd` subset, reusing shared helpers
- branches/jumps (`b*`, `jal`, `jalr`, `ret`, `ebreak`) return `.None` (control flow is
  caller's job) — document
- Register naming must match decoder output (ABI names if decoder emits them, e.g. `a0`,
  `sp`; `x0`/`zero` writes ignore semantics: assignments to zero should be skipped).

## Work items
1. Bounded operand parser helpers (split top-level commas, parse `#`/plain hex/dec immediates,
   memory `off(base)`, register naming zero detection) with caps/`.None` on failure.
2. Build ESIL expressions for supported operations; for `x0` destination return a no-op
   expression or evaluate without mutating x0 (document; e.g. push/pop result). For
   multi-byte little-endian loads/stores build byte loops/expressions using temp registers and
   document temp naming (`__tmp0` etc.) ensuring no collision semantics are tested.
3. Handle immediate sign extension already applied in operand text (parse negative values).
4. `lift_riscv_at`: dispatch by `img.info.arch` (`.Riscv32`/`.Riscv64`), read 4 bytes
   `img.read_upto(addr,4)`, `decode_riscv32/64`, then `lift_riscv`; compressed decode is already
   dispatched inside decode_riscv*.
5. Tests decode real vectors via `decode_riscv32`/`decode_riscv64` (e.g. `addi a0, a0, 1`,
   `lui`, `add`, `sub`, `sltiu`, `lw`/`sw`, `ld`/`sd`, `c.addi`, `c.li`, RV64 `addiw`) and
   pass lifted expressions to `eval_esil` on seeded `IlState`, asserting registers/memory;
   unsupported branches and malformed operands return `.None` without trapping; include
   `lift_riscv_at` on synthetic Image.

## Acceptance tests
`packages/engine/riscv_lift_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Per-arch FP/vector lifting, branch/control-flow modeling, syscalls, full RVC list beyond
common forms listed, MCP/TUI/decompiler integration.
