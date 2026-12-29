# WS-2.3 — Big-endian PowerPC decoder foundation

## Goal
Add big-endian PowerPC 32/64-bit decoding on top of the existing word-level PPC decoder
helpers, producing the same `Instruction` model for big-endian images and byte buffers.

## Background / references
- `packages/engine/ppc.blood` (little-endian PPC common decoder; word-level helpers
  `ppc_decode_word` etc. are private in the `engine` namespace and reusable from
  same-package files). `packages/engine/ppc_tests.blood` for test style.
- Big-endian PPC reads each 4-byte instruction word big-endian; relative/absolute branch
  target math is independent of endianness.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/ppc_be.blood`
- NEW `packages/engine/ppc_be_tests.blood`
- NEW `docs/workstreams/WS-2.3-ppc-be.md` (this brief)

Must not edit `ppc.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one big-endian PowerPC instruction from the first 4 bytes of `bytes`.
/// Returns `.None` when shorter than 4 bytes or unsupported by the shared decoder.
pub fn decode_ppc_be(bytes: [u8], addr: u64) -> Option<Instruction>

/// Disassembles up to `count` big-endian PPC instructions from `img` starting at `addr`,
/// bounded by `Image.read_upto`; stops on truncation/undecodable word.
pub fn disassemble_ppc_be(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```
`Instruction.size == 4`, `bytes` holds the original big-endian file-order bytes, and
mnemonic/operands/target match the little-endian decoder on the corresponding word.

## Work items
1. Safe 32-bit big-endian word read from `bytes`; call shared `ppc_decode_word` and build
   `Instruction` with original bytes slice.
2. Equivalence tests: same logical word encoded BE decodes same as LE helper on LE bytes
   (mnemonic/operands/addr/target).
3. `disassemble_ppc_be` loop with 4-byte reads, count handling, section-end/truncation stops,
   no traps on malformed/empty input.
4. Tests: representative PPC instructions (`addi`, `lis`, `lwz`, `stw`, `b`, `bl`, `blr`,
   `cmpi`, etc.) in big-endian bytes with operand/target assertions; truncated buffers and
   synthetic `Image` for disassemble; empty/out-of-range addresses return empty.

## Acceptance tests
`packages/engine/ppc_be_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Refactoring existing PPC decoder, endian auto-detection in loaders, wiring into
`engine.disassemble`/TUI/MCP/analysis, Altivec/VSX.
