# WS-2.1 — x86-64 x87 FPU decoder foundation

## Goal
Decode common x87 FPU instructions (opcodes `D8`–`DF`, plus `9B` wait and common no-operand
forms) into the existing `Instruction` model.

## Background / references
- Intel SDM x87 escaping opcodes `D8`–`DF` with ModRM (`reg` selects opcode group).
- `packages/engine/arch.blood` — `Instruction`, `decode_x86_64`, operand formatting style
  (`st(0)`, `st(1)`, memory operands like `dword [rax + 0x4]` / `qword [...]`).
- `packages/engine/arch_tests.blood` for tests; `docs/BLOOD_NOTES.md` for syntax/bounds rules.

## File scope
- NEW `packages/engine/x86_x87.blood`
- NEW `packages/engine/x86_x87_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-x87.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one x87 FPU instruction at the start of `bytes`.
/// Returns `.None` for non-x87 bytes, unsupported encodings or truncated operands.
pub fn decode_x86_x87(bytes: [u8], addr: u64) -> Option<Instruction>
```
Minimum coverage (document exact list in header):
- `D8`–`DF` with register and memory ModRM forms for common ops: `fld`/`fst`/`fstp`
  (m32fp/m64fp/m80fp, `fild`/`fistp`), `fadd`/`fsub`/`fmul`/`fdiv` (m32fp/m64fp and
  `st`/`st(i)` forms), `fcom`/`fcomp`/`fcompp`, `fchs`/`fabs`/`ftst`/`fxam`/`fld1`/`fldz`/
  `fldpi`/`fnop`/`fsqrt`/`fsin`/`fcos`/`frndint`, `fnstsw ax`, `fnstcw`/`fldcw`,
  `fwait` (`9B`), `fninit`/`finit` if straightforward.
- Memory operands use ModRM/SIB/disp decoding (reuse `arch.blood` private helpers if compatible
  or implement bounded local helpers); format memory width (`dword`, `qword`, `tword`).
- Handle the `D9/FNOP`, `DD`, `DF` group tables conservatively; unknown encodings return `.None`
  instead of guessing. Bounds-check all reads, reject instructions >15 bytes/truncated.
- Never trap on arbitrary `[u8]`/addr.

## Work items
1. Bounded ModRM/memory operand helper producing `[reg + disp]` text with x87 sizes.
2. Decode `D8`–`DF` register and memory forms per Intel group tables, producing mnemonic +
   operands and `size`/`bytes`.
3. Decode common standalone x87 opcodes (`9B`, `D9 E8` fld1, `D9 EE` fldz, `D9 E0` fchs,
   `D9 E1` fabs, `D9 FA` fsqrt, `DD E0` fnstsw ax, etc.).
4. Tests assert real byte encodings (e.g. `D9 45 FC` fld dword [rbp - 4], `DD 1C 24` fstp
   qword [rsp], `D9 E8` fld1, `DB E2` fnclex/fninit if chosen, `9B` fwait), register-form
   operands like `st, st(1)` ordering, memory far forms rejected/`.None`, truncated ModRM/SIB/
   displacement `.None`, and no traps on malformed inputs.

## Acceptance tests
`packages/engine/x86_x87_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `engine.disassemble`/analysis, x87 emulation or flag semantics, x87 stack modeling,
AVX/SSE.
