# WS-2.2 — AArch64 single-load/store pre/post-index + atomics decoder

## Goal
Decode AArch64 post-index/pre-index single loads/stores and common atomics/exclusives into the
existing `Instruction` model, filling gaps left by the unsigned-offset-only forms.

## Background / references
- ARMv8-A A64 encodings: load/store register (immediate) post-index/pre-index forms
  (`LDR/STR/LDRB/STRB/LDRH/STRH/LDRSB/LDRSH/LDRSW` with imm9 + writeback), pair
  pre/post-index `LDP/STP`; load/store exclusive (`LDXR/STXR/LDAXR/STLXR` byte/half/word/x)
  and common atomics (`LDADD/STADD/SWP/CAS` if straightforward).
- `packages/engine/arch.blood` (`Instruction`, `decode_aarch64`, operand style, helpers
  `a64_reg`/`a64_imm` private in same namespace), `packages/engine/aarch64_tests.blood`.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/aarch64_mem.blood`
- NEW `packages/engine/aarch64_mem_tests.blood`
- NEW `docs/workstreams/WS-2.2-aarch64-mem.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one AArch64 memory/atomic instruction word at virtual address `addr`.
/// Returns `.None` for unsupported encodings (integer ALU/FP etc.).
pub fn decode_aarch64_mem_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_aarch64_mem(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None`. Operand style must
match existing AArch64 decoder: registers `x0`/`w1`/`sp`/`xzr`/`wzr`, memory
`"[x1, #-8]!"` for pre-index, `"[x1], #8"` for post-index, `"[x1, #16]"` for unsigned offset,
exclusive/atomic operand order per ARM syntax (document).

## Work items
1. Decode post-index/pre-index single INT load/store encodings (top-level load/store group):
   size field (byte/half/word/dword), opc (load/store/load-sign-extend), imm9 signed offset
   in `[0, #imm]!` pre-index or `[0], #imm` post-index form; reject `writeback` misuse.
2. Decode pair pre/post-index `ldp`/`stp` (and `ldpsw`/`ldnp`/`stnp` if straightforward) with
   imm7 scaled by operand size; keep existing signed/width formatting.
3. Decode common exclusives/atomics: `ldxr`/`stxr`/`ldaxr`/`stlxr`/`clrex`/`ldar`/`stlr`
   byte/half/word/dword, plus `ldadd`/`stadd`/`swp`/`cas` variants if straightforward (32/64
   bit register operand ordering documented).
4. All decodes pure word bitfield matches with safe shifts/sext; never trap. Return `.None`
   if encoding doesn't match supported group.
5. Tests hand-encode real instruction words for each form (e.g. `ldr x0, [x1], #8`,
   `str w2, [sp, #-4]!`, `ldrb w3, [x4, #-1]!`, `ldrsh x5, [x6], #2`, `ldp x0, x1, [sp], #16`,
   `stxr w2, x3, [x4]`, `ldar x0, [x1]`), assert mnemonic/operands/size/bytes/addr; unsupported/
   short input returns `.None` without trapping.

## Acceptance tests
`packages/engine/aarch64_mem_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_aarch64`/`disassemble`/analysis, SIMD/FP load/store (handled by
`aarch64_fp.blood`), LSE full atomic matrix, SVE, endianness variants.
