# WS-2.3 — RISC-V system/CSR/fence instruction decoder

## Goal
Decode RISC-V RV32I/RV64I system instructions and CSR operations into the existing
`Instruction` model, completing the base integer decoder coverage.

## Background / references
- RISC-V system opcode `0x73` (SYSTEM): `ECALL` (imm12=0, funct3=0), `EBREAK` (imm12=1),
  `WFI`/`MRET`/`SRET`/`URET`/`SFENCE.VMA` (private/privileged funct7 values);
  CSR ops funct3: `CSRRW` (1), `CSRRS` (2), `CSRRC` (3), `CSRRWI` (5), `CSRRSI` (6),
  `CSRRCI` (7) with csr index imm12 and rs1/rd or zimm; `FENCE` opcode `0x0F` funct3=0
  with pred/succ bits; `FENCE.I` opcode 0x0F funct3=1; optional `PAUSE`/`FENCE.TSO` hints.
  Common CSR names map (e.g. `fflags`, `frm`, `fcsr`, `mvendorid`, `marchid`, `mimpid`,
  `mhartid`, `mstatus`, `mtvec`, `mepc`, `mcause`, `mtval`, `mie`, `mip`, `sstatus`, `stvec`)
  else `0x<hex>`.
- `packages/engine/riscv.blood` (read existing coverage; avoid duplicating already decoded
  instructions; new file can still decode full system subset for direct callers),
  `riscv_tests.blood`, `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/riscv_system.blood`
- NEW `packages/engine/riscv_system_tests.blood`
- NEW `docs/workstreams/WS-2.3-riscv-system.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one little-endian RISC-V system/fence instruction from `bytes` (4 bytes) at `addr`.
/// Returns `.None` for non-system/unsupported/truncated encodings.
pub fn decode_riscv_system(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds 4 input bytes, `target` `.None`. Format operands using
existing decoder's register naming (`a0`/`t0`/`zero`/`sp` style — inspect `riscv.blood`);
CSR names lowercase as listed or `0x<hex>` fallback; fence operands formatted e.g. `rw, rw`
from pred/succ bitmask (unknown bits included/hex documented).

## Work items
1. Decode `ecall`/`ebreak`/`wfi`/`mret`/`sret`/`uret`/`sfence.vma` encodings with exact
   funct7/imm12 matching; reserved SYSTEM encodings return `.None`.
2. Decode CSR immediate/register ops (`csrrw/csrrs/csrrc/csrrwi/csrrsi/csrrci`) with CSR name
   lookup, rd, rs1 or 5-bit zimm (`#0x...`), reject reserved funct3 (4) / invalid forms.
3. Decode `FENCE` (pred/succ 4-bit names/hex; optional `fence.tso`, `pause` if straightforward)
   and `FENCE.I`.
4. Pure bitfield decoding, safe sign/shift handling for RV32/64 differences if any (system ops
   mostly identical), no traps on arbitrary words/short bytes.
5. Tests hand-encode real little-endian words for ecall, ebreak, wfi, mret, sret, sfence.vma,
   csrrw a0, mstatus, a1, csrrs a0, cycle, zero, csrrwi a0, fflags, 3, csrrci, fence rw/rw,
   fence.i, reserved system word, unknown CSR fallback, truncated buffers; assert
   mnemonic/operands/size/bytes/addr and `.None`.

## Acceptance tests
`packages/engine/riscv_system_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_riscv32/64`/disassemble/analysis (integrator later), privileged spec full
CSR map, Hypervisor/Zicsr extensions beyond listed, execution semantics.
