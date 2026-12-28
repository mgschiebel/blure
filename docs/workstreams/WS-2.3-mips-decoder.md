# WS-2.3 — MIPS32/MIPS64 common decoder

## Goal
Add a pure-Blood little-endian MIPS decoder (base integer, loads/stores, branches/jumps,
multiply/divide/accumulator, system forms and common MIPS64 ops), wire it into generic
disassembly, ELF32/ELF64 `EM_MIPS` mapping, analysis blocks/xrefs and TUI arch recognition.

## File scope
- `packages/engine/mips.blood` (new), `mips_tests.blood` (new)
- `packages/engine/{arch,bin,anal,formats_tests,anal_tests}.blood`
- `packages/blure.tui/{app,app_tests}.blood`
- `docs/*`, `README.md`

## Work items
1. Decode R-type (`sll`/`srl`/`sra`/variable shifts, `jr`/`jalr`, `movz`/`movn`, `syscall`,
   `break`, `sync`, `mfhi`/`mflo`/`mthi`/`mtlo`, `mult`/`div`, integer/logic/slt, MIPS64
   `dadd*`/`dsub*`, SPECIAL2 `mul`/`madd*`/`msub*`/`clz`/`clo`), I-type arithmetic/logical,
   load/store (including `lwu`/`ld`/`sd`), branches (including likely/link variants), `lui`,
   and J-type `j`/`jal` with pseudodirect targets.
2. Keep memory operands `imm(base)` and signed immediates, populate `Instruction.target` for
   branches/jumps.
3. Map `EM_MIPS` in ELF32 and ELF64, dispatch `disassemble` for `Arch.Mips`, classify MIPS
   calls/jumps/branches/returns (`jr ra`) in analysis, recognize `mips` in TUI display.
4. Tests cover clang/llvm-objdump MIPS32 vectors, register/branch/jump forms, malformed input,
   ELF32 mapping, and synthetic MIPS analysis blocks.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Big-endian MIPS, delay-slot semantics/emulation, COP0/COP1/FPU, DSP/MMI/microMIPS, MIPS16e,
assembler, full MIPS64 instruction matrix, calling-convention/variable recovery.
