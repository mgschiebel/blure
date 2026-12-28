# WS-2.6 — Multi-architecture analysis blocks and xrefs

## Goal
Generalize recursive-traversal analysis (`engine.analyze`) beyond x86-64 so decoded AArch64 and
RISC-V code produces functions, basic blocks, and Call/Jump/CondJump xrefs with direct targets.

## File scope
- `packages/engine/anal.blood`
- `packages/engine/anal_tests.blood`

## Work items
1. Decode instructions per architecture through `decode_at` (x86-64, AArch64, RV32/RV64) and
   keep the symbol-only fallback for architectures without a decoder.
2. Classify call/jump/conditional/return instructions per architecture:
   - x86-64: `call`; `jmp`; `j*`/`loop*`; `ret`/`hlt`/`ud2`/`int3`.
   - AArch64: `bl`; `b`; `b.*`/`cbz`/`cbnz`/`tbz`/`tbnz`; `ret`.
   - RISC-V: `jal ra, …`; `jal zero, …`; `beq`/`bne`/`blt`/`bge`/`bltu`/`bgeu`; `ret`.
3. Keep the x86 main heuristic and RIP-relative Data xrefs x86-gated.
4. Queue direct call targets as new functions and split blocks at conditional branches and
   direct jumps, with the existing budgets/bounds.

## Acceptance tests
Existing x86 tests plus synthetic AArch64 (`bl`/`ret` blocks + Call xref) and
RISC-V (`beq`/`jal`/`ret` blocks + CondJump/Call xrefs) analysis tests.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Indirect call/jump resolution (GOT/PLT, `blx`/`blr`, `jalr`), switch tables, AArch64 ADRP/ADR
data xrefs, variable/type inference, deeper disassembly of undecoded opcodes.
