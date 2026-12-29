# WS-2.3 — ARM32 NEON/Advanced SIMD decoder foundation

## Goal
Decode common ARM32 NEON (Advanced SIMD) instructions into the existing `Instruction` model,
complementing the ARM integer and VFP decoders.

## Background / references
- ARMv7-A A32 NEON encodings (coprocessor 10/11 with `1111`/`1110` advanced SIMD pattern):
  three-same `vadd/vsub/vmul/vand/vorr/veor/vbic/vorn/vmin/vmax/vceq/vcgt/vcge/vaddl/vsubl/
  vmull/vmla/vmls`, two-reg misc `vabs/vneg/vnot/vcnt/vrev*/vcls/vclz`, modified immediate
  `vmov/vmvn/vorr/vbic` (vector immediate expansion), shifts by immediate `vshl/vshr/vsra`
  (register/imm), element/indexed mul/add `vmla`/`vmul` lane if straightforward, loads/stores
  `vldr`/`vstr` handled in VFP; `vld1/vst1/vldm/vstm` NEON block transfers if feasible.
- `packages/engine/arm.blood` (`Instruction`, formatting), `arm_vfp.blood` (VFP patterns
  helper style; avoid editing), `arm_tests.blood`, `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/arm_neon.blood`
- NEW `packages/engine/arm_neon_tests.blood`
- NEW `docs/workstreams/WS-2.3-arm-neon.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one ARM32 NEON/AdvSIMD instruction word at virtual address `addr`.
/// Returns `.None` for unsupported/non-NEON encodings.
pub fn decode_arm_neon_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_arm_neon(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None`. Format registers
as `q0`-`q15` or `d0`-`d31` with arrangement suffixes (`.8b/.16b/.4h/.8h/.2s/.4s/.2d` for q)
matching ARM style; document exact covered families in header.

## Work items
1. Identify NEON encodings via fixed top-level bits/A/S/U/size/Q fields; implement operand
   arrangement decode for covered families; reject reserved arrangements/invalid lanes with
   `.None`.
2. Decode three-same arithmetic/logic/comparison subset listed; decode two-register misc
   subset; decode vector modified immediate moves (`vmov`/`vmvn`/`vorr`/`vbic` immediate
   expansion into readable `#imm` or canonical value; document).
3. Decode shift-by-immediate subset and `vldm`/`vstm`/`vpush`/`vpop` NEON block transfer
   forms if straightforward; `vld1`/`vst1` at least common single-vector forms if time.
4. Pure word bitfield decoding with safe shifts/masks; no traps on arbitrary words/truncated.
5. Tests hand-encode representative A32 NEON words for each family (e.g. `vadd.i32 q0, q1,
   q2`, `vadd.u8 d0, d1, d2`, `vmul.i16`, `vand`, `vmov.i32 q0, #0`, `vneg.s32`, `vcnt.8`,
   `vshl.i32`, `vmull.s16`/`vmla` subset), assert mnemonic/operands/size/bytes/addr and
   `.None` for non-NEON/reserved/truncated inputs without trapping.

## Acceptance tests
`packages/engine/arm_neon_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_arm`/disassemble/analysis, full NEON instruction table, Thumb-2 NEON,
VFP scalar/vector conversions beyond covered, execution semantics.
