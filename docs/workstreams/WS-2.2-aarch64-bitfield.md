# WS-2.2 — AArch64 bitfield + multiply/divide/conditional-select depth

## Goal
Decode AArch64 bitfield manipulation (SBFM/BFM/UBFM, EXTR), multiply/divide and multiply-add
instructions, plus common conditional/flag operations into the existing `Instruction` model.

## Background / references
- ARMv8-A A64 encodings:
  - data-processing immediate bitfield: opc (SBFM=0, BFM=1, UBFM=2) in bits 29:30,
    `sf`/`N`/`immr`/`imms` -> aliases `lsl`/`lsr`/`asr`/`ubfx`/`sbfx`/`bfi`/`bfxil`/`sxtb`/
    `sxth`/`sxtw`/`uxtb`/`uxth` where recognized (document alias policy);
  - extract `EXTR` (data-processing register 1-source/subset);
  - data-processing register 3-source: `MADD`/`MSUB`/`MUL`, `SMADDL`/`SMSUBL`/`UMADDL`/`UMSUBL`,
    `SMULH`/`UMULH`; 2-source `UDIV`/`SDIV`, `LSLV`/`LSRV`/`ASRV`/`RORV`.
- `packages/engine/arch.blood` (`Instruction`, `decode_aarch64`, operand style helpers),
  `packages/engine/aarch64_tests.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/aarch64_bitfield.blood`
- NEW `packages/engine/aarch64_bitfield_tests.blood`
- NEW `docs/workstreams/WS-2.2-aarch64-bitfield.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one AArch64 bitfield/multiply/divide instruction word at `addr`.
/// Returns `.None` for unsupported encodings (ALU/branch/memory).
pub fn decode_aarch64_bitfield_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_aarch64_bitfield(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `target` `.None`. Register/operand
format matches existing AArch64 decoder (`x0`/`w1`/`xzr`/`wzr`, `#0x...` immediates).
Document whether bitfield aliases are emitted (preferred: emit canonical `sbfm`/`ubfm`/`bfm`
or aliases consistently) and tested.

## Work items
1. Decode data-processing immediate bitfield forms for 32/64-bit (`sf`), extracting
   `immr`/`imms`, validating `N` consistency (`N == sf` for bitfield ops), formatting operands
   `Xd, Xn, #immr, #imms` (document alias conversion if implemented).
2. Decode `EXTR Xd, Xn, Xm, #lsb` with sf/Rm/Rn/Rd fields and bounds-safe immediate.
3. Decode 3-source multiply-add (`MADD`/`MSUB` and long variants, `SMULH`/`UMULH`) and
   2-source shift/divide (`UDIV`/`SDIV`/`LSLV`/`LSRV`/`ASRV`/`RORV`), rejecting reserved
   opcode combinations (e.g. invalid op31/sf for long forms).
4. Ensure all shifts/masks are safe for u32/u64 (no overflow shifts), pure word decoding,
   never traps; `.None` for non-matching groups.
5. Tests hand-encode representative words (e.g. `ubfm x0, x1, #0, #7` (lsl alias),
   `ubfx x2, x3, #4, #8`, `sbfm w0, w1, #0, #7`, `bfi x0, x1, #8, #16`, `extr x0, x1, x2, #3`,
   `madd x0, x1, x2, x3`, `mul w0, w1, w2`, `udiv x0, x1, x2`, `sdiv w0, w1, w2`,
   `lslv x0, x1, x2`), asserting mnemonic/operands/size/bytes/addr and unsupported/truncated
   inputs return `.None` without trapping.

## Acceptance tests
`packages/engine/aarch64_bitfield_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_aarch64`/`disassemble`/analysis, flag-setting `ADDS`/`SUBS` forms,
FP/SIMD, atomics/memory forms already in other modules.
