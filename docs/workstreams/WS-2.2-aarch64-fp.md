# WS-2.2 — AArch64 FP/SIMD decoder foundation

## Goal
Decode common AArch64 floating-point and SIMD (AdvSIMD) instructions into the existing
`Instruction` model, complementing the integer decoder in `arch.blood`.

## Background / references
- ARMv8-A A64 encoding: fixed-width 32-bit words; scalar FP (`fmov`, `fadd`, `fsub`, `fmul`,
  `fdiv`, `fcmp`, `fcsel`, conversions) and vector load/store `ldr/str q/d/s`, `ldp/stp` of
  FP regs, plus common AdvSIMD data-processing (`dup`, `movi`, `add`, `sub`, `and`, `orr`,
  `eor`, `addp`, `ins`, `umov` etc. subset).
- `packages/engine/arch.blood` (`Instruction`, `decode_aarch64`, `a64_reg` etc. private helpers
  are in same namespace and reusable); `packages/engine/aarch64_tests.blood` for style.
- `docs/BLOOD_NOTES.md` (bounds, no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/aarch64_fp.blood`
- NEW `packages/engine/aarch64_fp_tests.blood`
- NEW `docs/workstreams/WS-2.2-aarch64-fp.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one AArch64 FP/SIMD instruction word at virtual address `addr`.
/// Returns `.None` when the word is not a supported FP/SIMD encoding.
pub fn decode_aarch64_fp_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 bytes of `bytes`; `.None` when shorter than 4 or unsupported.
pub fn decode_aarch64_fp(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` is `.None` (no branches in
this subset), and operand formatting matches existing AArch64 style (`d0`, `s1`, `q2`, `v0.4s`,
`[x0, #16]`, `#1.0` etc.). Document exact covered encodings in the header.

## Work items
1. Decode scalar FP encodings: `fmov` (reg-reg and immediate where practical), `fadd`, `fsub`,
   `fmul`, `fdiv`, `fneg`, `fabs`, `fsqrt`, `fcmp`/`fcmpe`, `fcsel`, `fcvt` between s/d
   (and `scvtf`/`ucvtf`/`fcvtzs`/`fcvtzu` if straightforward).
2. Decode FP load/store: unsigned-offset/register-offset/pre/post-index `ldr`/`str` for `b/h/s/d/q`
   FP/SIMD registers, and `ldp`/`stp` pairs for s/d/q with unsigned offset (bounded immediate
   scaling); format `[x0, #imm]` / `[x0, x1]` / pre/post-index forms.
3. Decode common AdvSIMD three-same data processing subset (`and`, `bic`, `orr`, `orn`, `eor`,
   `add`, `sub`, `mul`, `cmeq`, `umin`/`smin`/`umax`/`smax`, `shl`/`ushr`/`sshr` subset) and
   vector move/dup/ins/umov (`dup`, `movi`, `ins`, `umov`, `addp` vector) using arrangement
   suffixes `.8b/.16b/.4h/.8h/.2s/.4s/.2d` where encoded.
4. Every decode is pure word bit-field matching; no table reads from memory, never traps.
5. Tests cover representative real instruction words (hand-encoded constants) for each group,
   operand formatting, size/bytes/addr, `.None` for integer encodings/unsupported groups and
   short buffers.

## Acceptance tests
`packages/engine/aarch64_fp_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_aarch64`/`disassemble`/analysis, full AdvSIMD table, crypto extensions,
SVE/FP16/BF16, AArch32 NEON/VFP.
