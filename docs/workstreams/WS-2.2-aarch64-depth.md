# WS-2.2 — AArch64 decoder depth

## Goal
Extend the AArch64 decoder with common compiler output (load/store pairs, conditional select,
literal loads, byte/halfword/signed loads/stores) and add ADR/ADRP data xrefs to analysis.

## File scope
- `packages/engine/arch.blood`
- `packages/engine/anal.blood`
- `packages/engine/{aarch64_tests,anal_tests}.blood`
- `docs/*`

## Work items
1. Decode STP/LDP 32/64-bit signed-offset, pre-index (`!`) and post-index forms with signed
   scaled imm7 and SP base support.
2. Decode CSEL/CSINC/CSINV/CSNEG with condition code suffixes and 32/64-bit registers.
3. Decode literal `LDR`/`LDRSW` with PC-relative imm19 target formatting.
4. Extend unsigned-offset load/store to `ldrb`/`ldrh`/`strb`/`strh`/`ldrsb`/`ldrsh`/`ldrsw`
   with correct destination width and scaled offsets, preserving `ldr`/`str` word/dword forms.
5. Analysis records `Data` xrefs for `ADR`/`ADRP` operands (absolute formatted target).
6. Tests against clang/llvm-objdump aarch64 vectors plus synthetic ADR analysis xref test.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Post/pre-index single-register loads/stores, register-offset addressing, atomics (LDXR/STXR),
SIMD/FP/NEON, pointer authentication, branch-with-link aliases, full AArch64 opcode map.
