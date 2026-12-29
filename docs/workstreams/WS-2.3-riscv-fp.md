# WS-2.3 — RISC-V floating-point (F/D) decoder foundation

## Goal
Decode common RV32F/RV64D floating-point instructions into the existing `Instruction` model,
complementing the integer/RVC decoders.

## Background / references
- RISC-V F/D extension encodings: `flw` (0x07), `fld` (0x07 funct3=3), `fsw` (0x27),
  `fsd` (0x27 funct3=3); OP-FP opcode `0x53` with funct5/funct3/rm fields:
  `fadd.s/d`, `fsub.s/d`, `fmul.s/d`, `fdiv.s/d`, `fsqrt.s/d`, `fsgnj*`, `fmin/fmax`,
  `fmadd/fmsub/fnmsub/fnmadd` opcodes (0x43/0x47/0x4B/0x4F), `fcvt.*`, `fmv.x.w`/`fmv.w.x`,
  `fmv.x.d`/`fmv.d.x`, `feq/flt/fle.s/d`, `fclass.s/d`, `fcvt.w/wu/l/lu.s/d`,
  `fcvt.s.d`/`fcvt.d.s`.
- `packages/engine/riscv.blood` (register naming ABI style `a0`/`ft0`? check existing
  decoder; reuse private helpers if accessible), `packages/engine/riscv_tests.blood`,
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/riscv_fp.blood`
- NEW `packages/engine/riscv_fp_tests.blood`
- NEW `docs/workstreams/WS-2.3-riscv-fp.md` (this brief)

Must not edit `riscv.blood`/`riscv_c.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one little-endian RV32/64 float instruction (F/D) from the first 4 bytes of
/// `bytes` at `addr`. Returns `.None` for non-FP/unsupported/truncated encodings.
pub fn decode_riscv_fp(bytes: [u8], addr: u64, is64: bool) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None`. Use existing
RISC-V register naming style (inspect `riscv.blood`; `f0`-`f31` or ABI names `ft0` consistently)
and memory/offset formatting (`0x4(sp)` etc.) matching existing decoder. Include rounding-mode
suffix if existing style does or omit with documented policy.

## Work items
1. Decode FLW/FSW/FLD/FSD loads/stores with base+imm12 and FP register rd/rs2; reject FLD/FSD
   when `is64 == false` if encoding only meaningful on RV64 (or decode with documented note).
2. Decode OP-FP (`0x53`) funct7/funct5 groups: arithmetic, sign-injection, min/max, compares,
   conversions (`fcvt.*`), moves/classify, with `fmt` field S/D/W/L handling and `rm` bits
   ignored/validated; reject reserved funct7 combinations.
3. Decode FMA opcodes (`fmadd.s/d` etc.) with rs1/rs2/rs3/rd fields and format suffix.
4. Reject invalid `rs3`/rm combos where spec reserves them; bounds-safe; no traps on arbitrary
   bytes/addr.
5. Tests hand-encode representative words in little-endian bytes: `flw fa0, 0x4(sp)`,
   `fsd fs0, 0x8(a0)` (rv64), `fadd.s fa0, fa1, fa2`, `fsub.d`, `fmul.s`, `fdiv.d`,
   `fsqrt.s`, `fmadd.s`, `feq.d`, `flt.s`, `fcvt.w.s`, `fcvt.s.d`, `fmv.x.w`/`fmv.w.x`,
   `fclass.d`, assert mnemonic/operands/size/bytes and unsupported/truncated -> `.None`.

## Acceptance tests
`packages/engine/riscv_fp_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_riscv32/64`/`disassemble`/analysis, Zfh/Q/vector FP, rounding-mode
execution semantics, compressed FP (RVC) forms.
