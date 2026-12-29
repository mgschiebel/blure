# WS-2.3 — Big-endian MIPS32/64 decoder foundation

## Goal
Add big-endian MIPS32/64 decoding on top of the existing word-level MIPS decoder helpers,
producing the same `Instruction` model for big-endian images and byte buffers.

## Background / references
- `packages/engine/mips.blood` (little-endian MIPS DECODER; word-level helpers
  `mips_decode_word`, target/memory formatting are private in the `engine` namespace and
  reusable from same-package files). `packages/engine/mips_tests.blood` for test style.
- Big-endian MIPS reads each 4-byte instruction word as big-endian; branch/J target math is
  independent of endianness.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md` (bounds checks, native Blood only).

## File scope
- NEW `packages/engine/mips_be.blood`
- NEW `packages/engine/mips_be_tests.blood`
- NEW `docs/workstreams/WS-2.3-mips-be.md` (this brief)

Must not edit `mips.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one big-endian MIPS32/64 instruction from the first 4 bytes of `bytes`.
/// Returns `.None` when shorter than 4 bytes or unsupported by the shared decoder.
pub fn decode_mips_be(bytes: [u8], addr: u64) -> Option<Instruction>

/// Disassembles up to `count` big-endian MIPS instructions from `img` starting at `addr`,
/// reading via `Image.read_upto` (section-bounded); stops on truncation/undecodable word.
pub fn disassemble_mips_be(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```
`Instruction.size == 4`, `bytes` holds the original big-endian 4 bytes in file order, and
mnemonic/operands/target match the little-endian decoder for the same logical word.

## Work items
1. Read a 32-bit big-endian word safely from `bytes` (no off-by-one/overflow) and call the
   shared MIPS word decoder; assemble `Instruction` with original bytes slice.
2. Handle little-endian vs big-endian byte-order tests: same instruction logical bytes in BE
   order decode identically to LE decoder on LE bytes (mnemonic/operands/target/addr).
3. `disassemble_mips_be` loop with 4-byte reads, count cap as passed, stopping cleanly at
   section end/bad word; never traps on malformed/empty input.
4. Tests: encode representative MIPS instructions (add/addiu/lw/sw/beq/j/jal/`sll` NOP etc.)
   in big-endian bytes, assert mnemonic/operands/size/bytes/target; test truncated 0-3 bytes,
   unsupported word, and synthetic `Image` with big-endian bytes for disassemble; misaligned/
   out-of-range addresses return empty without trapping.

## Acceptance tests
`packages/engine/mips_be_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Decoupling the shared decoder into a new API, MIPS endian auto-detection in the loader,
wiring into `engine.disassemble`/ELF mapping/TUI/MCP, new opcode families.
