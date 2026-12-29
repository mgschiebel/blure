# WS-2.3 — ARM32 VFP/NEON decoder foundation

## Goal
Decode common ARM32 VFPv3/VFPv4 floating-point instructions into the existing `Instruction`
model, complementing the ARM A32 integer decoder in `packages/engine/arm.blood`.

## Background / references
- ARMv7-A A32 VFP instruction encodings (coprocessors 10/11): `vmov`, `vadd`, `vsub`, `vmul`,
  `vdiv`, `vnmla`/`vnmls`/`vmla`/`vmls`, `vneg`/`vabs`/`vsqrt`, `vcmp`/`vcmpe`, `vcvt`,
  `vldr`/`vstr` (single `s`/double `d`), `vpush`/`vpop`/`vldm`/`vstm` (block transfers),
  `vmrs`/`vmsr` if straightforward; single vs double precision from `sz`/`D`/`Vd`/`Vn`/`Vm`
  register fields (`s0`-`s31`, `d0`-`d31`).
- `packages/engine/arm.blood` (`Instruction`, ARM operand formatting, private helpers same
  namespace), `packages/engine/arm_tests.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/arm_vfp.blood`
- NEW `packages/engine/arm_vfp_tests.blood`
- NEW `docs/workstreams/WS-2.3-arm-vfp.md` (this brief)

Must not edit `arm.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one ARM32 VFP/NEON instruction word at virtual address `addr`.
/// Returns `.None` for non-VFP/unsupported encodings.
pub fn decode_arm_vfp_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_arm_vfp(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None` (no branches in
this subset). Format operands consistently with `arm.blood` style (registers `s0`/`d1`,
`[r0, #-8]` memory, `{d8-d9}` lists); document exact covered list in the header.

## Work items
1. Recognize coprocessor 10/11 (`cond` nibble ignored/kept, bits 27:24 `1110`, cpnum bits
   11:8 `1010`/`1011`) and decode VFP data-processing register/memory forms for the listed
   arithmetic/compare/convert/move instructions with correct `sz` handling (s vs d registers,
   d-register bits from D/Vd/Vn/Vm fields, VFPv3 32 double registers where relevant).
2. Decode `vldr`/`vstr` single/double with U/D/imm8*4 offset, base register, writeback bit if
   applicable; `vpush`/`vpop` and `vldm`/`vstm` register lists with start/count formatting
   (`{d8-d11}` when count > 1, `{d8}` when 1); reject invalid count 0/overflow.
3. Decode conversions/compares (`vcvt` between float/int or s/d, `vcmp`/`vcmpe` with register
   or zero) at least for common forms; unsupported/reserved encodings return `.None`.
4. Pure word bitfield decoding, no memory/FFI/traps on arbitrary words; max 15-byte instruction
   irrelevant (fixed 4 bytes).
5. Tests hand-encode representative A32 VFP words (e.g. `vadd.f64 d0, d1, d2`,
   `vmul.f32 s0, s1, s2`, `vldr d0, [r1, #16]`, `vstr s3, [r2, #-4]`,
   `vpush {d8-d11}`, `vpop {d8-d9}`, `vcmp.f64 d0, d1`, `vmov.f32 s0, s1`,
   `vcvt.s32.f64 s0, d1` subset), assert mnemonic/operands/size/bytes/addr and `.None` for
   non-VFP words/truncated buffers without trapping.

## Acceptance tests
`packages/engine/arm_vfp_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_arm`/`disassemble`/analysis, full NEON/Advanced SIMD vector table, VFP
exception/condition semantics execution, Thumb-2 VFP encodings, big-endian.
