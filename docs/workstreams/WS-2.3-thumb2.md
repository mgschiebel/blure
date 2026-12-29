# WS-2.3 — Thumb-2 32-bit decoder foundation

## Goal
Decode common 32-bit Thumb-2 instructions (`BL`, wide moves/arithmetic, wide loads/stores,
push/pop, bitfield ops) into the existing `Instruction` model, building on the 16-bit Thumb
decoder foundation.

## Background / references
- ARMv7-M/ARMv8-M Thumb-2 32-bit encodings: first halfword `11101`/`11110`/`11111` prefixes;
  `BL`/`BLX`, `MOVW`/`MOVT`, `ADDW`/`SUBW`/`ADD`/`SUB` modified-immediate, `LDR.W`/`STR.W`
  with imm12/PLD-ish forms, `LDM`/`STM`/`PUSH.W`/`POP.W`, `UBFX`/`SBFX`/`BFI`/`BFC`,
  `UXTB`/`SXTB`/`UXTH`/`SXTH`, `IT` blocks are 16-bit and may be out of scope.
- `packages/engine/arm.blood` (`decode_arm`, `decode_thumb`, existing `Instruction` formatting
  style) and `packages/engine/arm_tests.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/thumb2.blood`
- NEW `packages/engine/thumb2_tests.blood`
- NEW `docs/workstreams/WS-2.3-thumb2.md` (this brief)

Must not edit `arm.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one 32-bit Thumb-2 instruction from `bytes` (4 bytes, little-endian halfword pair).
/// Returns `.None` for 16-bit/unsupported/truncated encodings.
pub fn decode_thumb2(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds the 4 input bytes, `addr` is the virtual address of the
first halfword, branch `target` set for `BL`/`B.W` where the encoding is relative to PC
(Thumb PC = addr + 4). Operand formatting matches ARM decoder style (`r0`-`r12`, `sp`, `lr`,
`pc`, `#imm`, `[r0, #imm]`).

## Work items
1. Check top 5 bits select a 32-bit encoding family; decode the two halfwords safely, never
   trapping.
2. Implement:
   - `B.W` (T4 unconditional branch) and `BL` (T1) with correct sign extension and PC+4 base;
   - `MOVW`/`MOVT` (`imm16` split across halfwords);
   - `ADDW`/`SUBW` (and `ADD`/`SUB` modified-immediate subset if feasible);
   - `LDR.W`/`STR.W` unsigned imm12 and `B`/`H`/`SB`/`SH`/`D`/`LDRD`/`STRD` subset;
   - `PUSH.W`/`POP.W` and `LDM.W`/`STM.W` register-list forms;
   - bitfield ops `SBFX`/`UBFX`/`BFI`/`BFC`, extension ops `SXTB.W`/`SXTH.W`/`UXTB.W`/
     `UXTH.W` if straightforward.
3. Sign-extension helpers for 20/24-bit branch offsets and 12/16-bit immediates must be
   overflow-safe; masked/truncated operands return `.None` when encoding invalid (e.g. both
   halfword lists empty).
4. Tests hand-encode representative Thumb-2 byte pairs (little-endian), verifying mnemonic,
   operands, `size == 4`, `target` for `BL`/`B.W`, and `.None` for 16-bit first halfwords,
   truncated buffers and malformed encodings.

## Acceptance tests
`packages/engine/thumb2_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `engine.disassemble`/`anal.blood`, full Thumb-2 table (IT/VFP/NEON/coprocessor),
Thumb-2 analysis block sizing, ARM A32 changes.
