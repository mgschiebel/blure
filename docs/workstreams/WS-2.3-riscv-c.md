# WS-2.3 — RISC-V RVC compressed instruction decoder foundation

## Goal
Decode RISC-V RV32C/RV64C 16-bit compressed instructions into the existing `Instruction` model,
complementing the RV32I/RV64I+M decoder in `packages/engine/riscv.blood`.

## Background / references
- RISC-V C extension encodings (quadrants 00/01/10, 16-bit little-endian halfwords):
  `c.addi4spn`, `c.fld`/`c.lw`/`c.ld`/`c.flw`/`c.fsd`/`c.sw`/`c.sd`, `c.nop`/`c.addi`,
  `c.jal` (RV32) / `c.addiw` (RV64), `c.li`, `c.addi16sp`/`c.lui`, `c.srli`/`c.srai`/
  `c.andi`/`c.sub`/`c.xor`/`c.or`/`c.and`/`c.subw`/`c.addw`, `c.j`, `c.beqz`/`c.bnez`,
  `c.slli`, `c.fldsp`/`c.lwsp`/`c.ldsp`/`c.flwsp`/`c.fsdsp`/`c.swsp`/`c.sdsp`,
  `c.jr`/`c.mv`/`c.ebreak`/`c.jalr`/`c.add`.
- `packages/engine/riscv.blood` (`decode_riscv32`/`decode_riscv64`, `Instruction` operand style,
  register names `x0`-`x31` or ABI names — match existing style); `packages/engine/riscv_tests.blood`.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/riscv_c.blood`
- NEW `packages/engine/riscv_c_tests.blood`
- NEW `docs/workstreams/WS-2.3-riscv-c.md` (this brief)

Must not edit `riscv.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one 16-bit RVC compressed instruction from the first 2 bytes of `bytes`.
/// `addr` is the virtual address for branch targets (PC-relative). `is64` selects RV64C
/// semantics where encodings differ (c.fld/c.ld vs c.flw/c.lw, c.jal vs c.addiw).
pub fn decode_riscv_c(bytes: [u8], addr: u64, is64: bool) -> Option<Instruction>

/// Disassembles up to `count` compressed instructions starting at `addr` from `img`,
/// bounded by section reads; stops on truncation/unsupported encoding.
pub fn disassemble_riscv_c(img: Image, addr: u64, is64: bool, count: u64) -> Vec<Instruction>
```
`Instruction.size == 2` (except where RVC expansion isn't done; always 2 bytes consumed),
`bytes` holds the 2 input bytes, branch instructions set `target` (absolute `addr + imm`,
document PC semantics; RISC-V branches use `addr` not PC+4), `c.jalr`/`c.jr` target `.None`
unless obvious.

## Work items
1. Decode the three quadrants and funct3/funct2/opcode bitfields with correct immediate
   reassembly/sign extension (CIW, CL, CS, CA, CB, CJ, CR, CSS, CI formats) using safe
   helpers; never trap.
2. Implement RV32C/RV64C common instructions listed above; document any encodings deliberately
   unsupported returning `.None` (e.g. FP compressed loads/stores may be implemented or `.None`
   with note).
3. Format operands consistently with existing RISC-V decoder (check `riscv.blood` register
   naming and `#imm`/hex style); expand register numbers to `sp`/`ra` etc. only if existing
   decoder does; otherwise `xN` consistently.
4. `disassemble_riscv_c` uses `img.read_upto(cur, 2)` and advances by 2; stops at section end
   or `.None`.
5. Tests cover each quadrant: `c.nop`/`c.addi`, `c.li`, `c.addi16sp`, `c.lui`, `c.mv`/`c.add`,
   `c.jr`, `c.beqz`/`c.bnez` target, `c.j` target, `c.lw`/`c.sw`, `c.ld`/`c.sd` (RV64),
   `c.slli`/`c.srli`/`c.srai`, `c.andi`, `c.sub`/`c.xor`/`c.or`/`c.and`, `c.ebreak`, and
   malformed/unsupported/truncated cases returning `.None`; plus synthetic `Image` for
   `disassemble_riscv_c`.

## Acceptance tests
`packages/engine/riscv_c_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `engine.disassemble`/`anal.blood`/TUI/MCP, Zcb/Zcmp/Zcb extensions, instruction
expansion/macro-op rewriting, FP compressed forms beyond straightforward encoding if skipped.
