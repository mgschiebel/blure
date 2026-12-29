# WS-2.10 — MIPS instruction → ESIL lifter foundation

## Goal
Lift decoded MIPS32/64 instructions into ESIL expressions executable by `engine.eval_esil`,
completing a basic MIPS lifter alongside x86-64/AArch64/ARM/RISC-V.

## Background / references
- `packages/engine/mips.blood` (`decode_mips` LE, `mips_decode_word`, operand style
  `0x10(sp)` memory, registers `t0`, `a0`, `zero`, `$`? match existing), `mips_be.blood`
  (`decode_mips_be`), `mips_fp.blood`.
- `packages/engine/il.blood` (`IlState`, `eval_esil` caps), `x86_lift.blood`,
  `aarch64_lift.blood`, `arm_lift.blood`, `riscv_lift.blood` (wave 9 in progress; read if
  present after merge) for style/tests.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds).

## File scope
- NEW `packages/engine/mips_lift.blood`
- NEW `packages/engine/mips_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-mips-lift.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded MIPS instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_mips(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img`
/// (`.Mips` little-endian via decode_mips; other arches `.None`).
pub fn lift_mips_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact covered list + width/temp policy in header):
- immediate/upper: `lui`, `addi`/`addiu`, `slti`/`sltiu`, `andi`/`ori`/`xori`, `sll`/`srl`/
  `sra` (shamt), `lw`/`sw`, `lb`/`lbu`/`lh`/`lhu`/`sb`/`sh` loads/stores with `off(base)`
  operand text; sign/zero extension; little-endian byte assembly/disassembly via documented
  temp registers (`__tmp?`) within token/step caps
- register ALU: `add`/`addu`/`sub`/`subu`/`and`/`or`/`xor`/`nor`/`slt`/`sltu`/`sllv`/`srlv`/
  `srav`, `mult`/`div` only if straightforward (document `.None` otherwise)
- `nop`/`move` aliases if decoder emits them; branches/jumps (`j`/`jal`/`jr`/`beq`/`bne`/`bgtz`
  etc.) and `syscall` return `.None` (document); `zero`/`$zero` destination writes ignored
- Register naming must match decoder output (e.g. `t0`, `a0`, `sp`, `zero`); map `zero` reads
  as constant 0 if decoded.

## Work items
1. Bounded operand parsing helpers (split commas, parse hex/dec/negative immediates, memory
   `off(base)` with optional sign, register names, zero detection) with caps and `.None`.
2. Build ESIL expressions for supported ops using `eval_esil` grammar (assignments
   `t0,1,=`, `+=`, arithmetic; `x0`/zero handling; memory bytes via loops/temp regs keeping
   token <= 64; document little-endian).
3. `lift_mips_at`: read 4 bytes via `img.read_upto(addr, 4)`, call decode_mips, lift_mips.
4. Tests decode real LE byte vectors via `decode_mips` (addiu/add/addu/subu/lui/ori/andi/
   sll/sltu/lw/sw/lb/lbu/zero dest) and pass lifted expressions to `eval_esil` seeded state,
   asserting registers/memory; unsupported branches/malformed/truncated operands -> `.None`
   without traps; `lift_mips_at` on synthetic Image.

## Acceptance tests
`packages/engine/mips_lift_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
FP/COP1 lifting, branch/control-flow modeling, delayed slots, syscalls, big-endian wrapper
dependency, MCP/TUI/decompiler integration.
