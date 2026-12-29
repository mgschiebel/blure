# WS-2.3 — MIPS COP1 floating-point decoder foundation

## Goal
Decode common MIPS32/MIPS64 COP1 floating-point instructions (single/double) into the existing
`Instruction` model, complementing the integer decoder in `packages/engine/mips.blood`.

## Background / references
- MIPS COP1 (`opcode` bits 31:26 = `0x11`): `mfc1`/`mtc1`/`mfc1.d`/`mtc1.d`/`cfc1`/`ctc1`,
  `lwc1`/`swc1`/`ldc1`/`sdc1`; FP arithmetic `add.s`/`add.d`, `sub`, `mul`, `div`, `sqrt`,
  `abs`, `mov`, `neg`, `round/trunc/ceil/floor.w.*`, `cvt.*`, `c.<cond>.s/d` (compare with
  `fcc` cc field), `bc1t`/`bc1f` branches (optional), `movf/movt`/`movz/movn` forms if
  straightforward.
- `packages/engine/mips.blood` (register/format helpers private same namespace; LE decoder),
  `packages/engine/mips_tests.blood` for style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/mips_fp.blood`
- NEW `packages/engine/mips_fp_tests.blood`
- NEW `docs/workstreams/WS-2.3-mips-fp.md` (this brief)

Must not edit `mips.blood`/`mips_be.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one little-endian MIPS COP1 instruction from the first 4 bytes of `bytes`.
/// Returns `.None` for non-COP1/unsupported/truncated encodings.
pub fn decode_mips_fp(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes. Format operands consistent with
`mips.blood` (`f0`/`f2` FP regs, `$t0`/`t0` integer names match existing decoder style,
memory `0x10(sp)`, immediates hex). Branch target if `bc1t`/`bc1f` implemented uses MIPS
branch delay semantics same as existing `mips_target`.

## Work items
1. Decode lwc1/swc1/ldc1/sdc1 (opcodes 0x31/0x39/0x35/0x3D) with base+offset memory operand
   and FP register ft.
2. Decode COP1 transfer/control (`mfc1`/`mtc1`/`cfc1`/`ctc1` and 64-bit forms where
   straightforward) from the COP1 subopcode table.
3. Decode FP arithmetic/convert/compare instructions using funct + fmt (S/D/W/L) fields:
   single vs double mnemonic suffix (`.s`/`.d`), register fields (fs/ft/fd), `c.<cond>.<fmt>`
   with condition code naming (e.g. `c.eq.s`, `c.lt.d`, `c.le`, `c.un`, `c.ngt`, etc. — map
   the 4-bit condition codes), reject reserved fmt/funct combos.
4. Optional `bc1t`/`bc1f`/`bc1tl`/`bc1fl` with target and `.None` for malformed offsets.
5. Tests hand-encode representative words (endianness test for LE bytes): `lwc1 f0, 0x10(sp)`,
   `swc1 f2, -0x4(a0)`, `add.s f0, f1, f2`, `mul.d f4, f5, f6`, `sqrt.s`, `cvt.d.s`,
   `c.eq.d f0, f2`, `mfc1 t0, f0`, `mtc1 t1, f1`, compare names/operands/size/bytes, and
   non-COP1/truncated/reserved -> `.None` without traps.

## Acceptance tests
`packages/engine/mips_fp_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_mips`/`disassemble`/analysis, MIPS16/microMIPS FP, MSA/DSP, big-endian
wrapper (later via mips_be), FP execution semantics.
