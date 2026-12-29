# WS-2.3 — PowerPC floating-point decoder foundation

## Goal
Decode common PowerPC floating-point instructions into the existing `Instruction` model,
complementing the integer PPC decoder in `packages/engine/ppc.blood`.

## Background / references
- PowerPC FP encodings: opcode 63 (A-form/VA-form/X-form floating-point): `fadd/fsub/fmul/
  fdiv/fsqrt`, `fmul`/`fmadd`/`fmsub`/`fnmadd`/`fnmsub`, `fmr`/`fneg`/`fabs`/`fnabs`, `frsp`,
  `fctiw`/`fctiwz`/`fcfid`, `fcmpu`/`fcmpo`, `mffs`/`mtfsf`, `fsel`; opcode 48/50/52/54/56
  `lfs/lfsu/lfd/lfdu/stfs/stfsu/stfd/stfdu` (D-form), `psq_l`/`psq_st` if straightforward;
  opcode 59/63 A-form `stfdu` etc.; record bit `.` suffix setting CR0 (format `mnemonic` with
  trailing `.`? match existing ppc style; document).
- `packages/engine/ppc.blood` (`Instruction`, `ppc_decode_word`, register naming `r0`/`f0`,
  helper style), `ppc_tests.blood`, `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/ppc_fp.blood`
- NEW `packages/engine/ppc_fp_tests.blood`
- NEW `docs/workstreams/WS-2.3-ppc-fp.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one little-endian-stored PowerPC FP instruction word at virtual address `addr`.
/// Returns `.None` for unsupported/non-FP encodings.
pub fn decode_ppc_fp_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_ppc_fp(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None`. Format operands
consistent with `ppc.blood` (`f0`-`f31`, `r0`/`rA` style, memory `0x10(r1)`, immediates hex).

## Work items
1. Decode D-form load/store FP (`lfs/lfd/stfs/stfd` + update forms) with base+offset and FRT/FRS
   register fields, rejecting invalid update/size combos as reserved if spec reserves.
2. Decode X-form/A-form FP arithmetic/compare/move/convert subset (opcode 59/63) with
   funct5/funct fields, register ordering (`frD, frA, frB` etc.), Rc/record suffix behavior
   (emit mnemonic with `.` when Rc set if feasible, document), `fcmpu`/`fcmpo` crf field
   (`cr0`-`cr7` or plain number).
3. Decode common immediate/control forms (`mffs`, `mtfsf`) and reject reserved/unknown fields
   with `.None`. Pure bitfield decode; no traps on arbitrary/short bytes.
4. Tests hand-encode representative PPC FP words (LE byte order): `lfs f0, 0x10(r1)`,
   `lfd f1, -0x8(r2)`, `stfs f2, 0x4(r3)`, `stfd f3, 0x0(r4)`, `fadd f0, f1, f2`,
   `fsub`, `fmul`, `fdiv`, `fsqrt`, `fmr`, `fneg`, `fabs`, `fmadd` (A-form), `fcmpu cr0, f0, f1`,
   `fctiwz`, `mffs`, record-suffix variant if supported; assert mnemonic/operands/size/bytes/
   addr and `.None` for non-FP/truncated/reserved words.

## Acceptance tests
`packages/engine/ppc_fp_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_ppc`/disassemble/analysis, Altivec/VSX/paired-single full table,
big-endian wrapper, execution semantics.
