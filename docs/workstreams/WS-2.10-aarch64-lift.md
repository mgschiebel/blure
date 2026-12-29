# WS-2.10 — AArch64 instruction → ESIL lifter foundation

## Goal
Lift decoded AArch64 instructions into ESIL expressions executable by `engine.eval_esil`,
complementing the x86-64 lifter (`packages/engine/x86_lift.blood`).

## Background / references
- `packages/engine/arch.blood` (`decode_aarch64`, `Instruction { addr, size, bytes, mnemonic,
  operands, target }`; AArch64 operand formatting e.g. `"x0, x1, #0x10"`, `"x0, [x1, #16]"`).
- `packages/engine/il.blood` (`IlState`, `eval_esil`: registers, byte memory `[ADDR]`,
  assignments `reg,val,=`, `+=`, `-=`, stack ops, arithmetic, `?{ }`).
- `packages/engine/x86_lift.blood` for style/round-trip test patterns.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/aarch64_lift.blood`
- NEW `packages/engine/aarch64_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-aarch64-lift.md` (this brief)

Must not edit `arch.blood`, `il.blood`, `x86_lift.blood`, other existing engine files, MCP/TUI
packages, `README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded AArch64 instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_aarch64(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img` (`.None` when undecodable).
pub fn lift_aarch64_at(img: Image, addr: u64) -> Option<str>
```
Minimum supported subset (document exact covered list + width policy in header):
- moves/arithmetic: `movz`/`mov`/`movn` (register/imm), `add`/`sub`/`adds`/`subs` with
  register or `#imm` operand, `and`/`orr`/`eor`, `lsl`/`lsr`/`asr`/`lslv` subset, `cmp`/`cmn`,
  `neg`/`mvn` if emitted by decoder
- `adr`/`adrp` as constant address push (if guard)
- loads/stores: `ldr`/`str` for `x`/`w` with `[base, #imm]` / `[base]` and register offset if
  practical; byte/halfword forms if straightforward; `stp`/`ldp` pair if straightforward
- `b`/`bl`/`b.cond`/`cbz`/`cbnz`/`ret`/`nop`/`br`/`blr` may return `.None` (control flow is
  caller's job) or a documented minimal expression; document choice.
- Word-register policy: map `w0`..`w30` to ESIL register `w0`.. or `x0` masked to 32 bits;
  choose one policy, keep deterministic, and dump it in the header comment. Register names
  `xzr`/`wzr` map to constant 0, `sp` stays `sp`.

## Work items
1. Bounded operand splitting/parsing helpers (top-level commas, `#imm` decimal/hex, negative
   immediates, memory `[base, #imm]`/`[base]`, register detection); reject overlong/unknown
   operands with `.None`.
2. Build ESIL expressions for supported operations using `eval_esil` grammar; for byte memory
   loads/stores in 64-bit registers use fixed temp registers/shift-or byte loops and keep
   every ESIL token under `MAX_IL_TOKEN` (64) and expressions under VM step caps; document
   temp names and byte order (little-endian).
3. `lift_aarch64_at`: `img.read_upto(addr, 4)`, `decode_aarch64`, then `lift_aarch64`.
4. Tests decode real AArch64 words/bytes (e.g. `movz x0, #0x2a`, `mov x1, x2`, `add x0, x1, #4`,
   `sub sp, sp, #0x10`, `ldr x0, [x1]`, `str w0, [x1, #4]`, `cmp x0, #0`, `lsl x0, x1, #2`),
   pass lifted output to `eval_esil` with seeded `IlState`, assert register/memory/flag outcomes
   and unsupported/malformed operands return `.None` without trapping.

## Acceptance tests
`packages/engine/aarch64_lift_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Other arch lifters, branch/control-flow modeling, FP/SIMD lifting, syscalls, MCP/TUI wiring,
integration into `anal.blood`/decompiler.
