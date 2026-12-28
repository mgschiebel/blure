# WS-2.3 — ARM (A32) + Thumb common decoder

## Goal
Add a pure-Blood common-subset decoder for ARM A32 and 16-bit Thumb (plus 32-bit BL), wire it
into generic disassembly and ELF32 ARM detection (entry/symbol Thumb bit handling), and extend
analysis to ARM/Thumb blocks and branch/call/return classification.

## File scope
- `packages/engine/arm.blood` (new)
- `packages/engine/arch.blood`, `packages/engine/types.blood`
- `packages/engine/elf32.blood`
- `packages/engine/anal.blood`
- `packages/engine/arm_tests.blood` (new), `anal_tests.blood`, `formats_tests.blood`
- `packages/blure.tui/app.blood`, `packages/blure.tui/app_tests.blood`

## Work items
1. A32: data-processing immediate/register (with condition/S suffixes), single load/store
   immediate/register, extra halfword/signed load/store immediate, LDM/STM with push/pop
   aliases, MUL/MLA, MOVW/MOVT, B/BL (PC+8), BX/BLX, SVC, MRS, NOP, conditional suffixes.
2. Thumb: 16-bit shifts/ALU/imm/load-store/SP-relative/push-pop/hints/conditional and
   unconditional branches/BX/BLX/SVC, plus the 32-bit BL pair; 32-bit Thumb-2 beyond BL and
   compressed/misc spaces return `.None`.
3. ELF32: map ARM entry bit 0 to `Arch.Thumb`, clear entry/symbol Thumb bit; `Arch.Thumb`
   name and TUI arch recognition.
4. Analysis: decode ARM/Thumb instructions, classify calls (`bl`/conditional `bl`), branches
   (`b`/B-cond), returns (`bx lr`, `pop {..., pc}`, `mov pc, lr`) and build blocks/xrefs.
5. Tests assert decodings against clang/llvm-objdump ARMv7 vectors, malformed/unsupported
   inputs, ELF32 Thumb mapping and synthetic ARM/Thumb analysis fixtures.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Full A32/Thumb-2 instruction matrix, media/NEON/DSP/VFP/system-space ops, IT blocks,
big-endian ARM, assembler, ARM analysis calling-convention/variable inference.
