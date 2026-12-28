# WS-2.3 — RISC-V (RV32I/RV64I + M) decoder

## Goal
Decode fixed-width 32-bit RISC-V base integer instructions (RV32I/RV64I) plus the M extension,
with standard ABI register names and branch/jump targets, dispatched through `engine.disassemble`
and ELF32/ELF64 arch detection already in place.

## File scope
- `packages/engine/riscv.blood` (new)
- `packages/engine/arch.blood` (generic dispatch)
- `packages/engine/riscv_tests.blood` (new)

## Work items
1. Decode LUI/AUIPC, JAL/JALR (with `ret` alias), conditional branches, loads/stores, OP-IMM/OP,
   RV64 OP-IMM-32/OP-32, M-extension mul/div/rem, fences and system/CSR instructions.
2. Sign-extend I/S/B/U/J immediates, populate `Instruction.target` for JAL and branches, and
   keep memory operands in `imm(base)` form.
3. Reject compressed RVC (low bits != 11), unsupported funct3/funct7 and truncated input without
   trapping; return `.None` for RV64-only instructions when decoding RV32.
4. Add `decode_riscv32`/`decode_riscv64` and `disassemble_riscv32`/`disassemble_riscv64`,
   dispatch from `engine.disassemble`, and report support from `arch_supports_disassembly`.

## Acceptance tests
`riscv_tests.blood` covers integer/memory/branch/upper-immediate/shift/word/system/CSR forms,
RV32 rejection of RV64-only ops, generic dispatch, compressed/truncated input, and target fields.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
RVC compressed instructions, floating-point/vector/crypto extensions, assembler, RISC-V
analysis blocks (follow-up analysis workstream), big-endian targets.
