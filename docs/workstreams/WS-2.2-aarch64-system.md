# WS-2.2 — AArch64 system instructions and barriers decoder

## Goal
Decode common AArch64 system/hint/barrier/exception instructions into the existing
`Instruction` model, filling gaps beyond integer/FP/memory SIMD decoders.

## Background / references
- ARMv8-A A64 encodings: hints `NOP`/`YIELD`/`WFE`/`WFI`/`SEV`/`SEVL`/`ISB`/`BTI`/`PSB`/
  `CSDB`/`XPAC*` subset; barriers `DMB`/`DSB`/`ISB` with option field (`sy`, `st`, `ld`,
  `ish`, `ishst`, `nsh`, `osh`, `oshld` etc.); `CLREX`, `DMB`/`DSB` aliases; system
  instructions `MRS Xt, sysreg`, `MSR sysreg, Xt`, `SYS #op1, Cn, Cm, #op2[, Xt]`, `SYSL Xt,
  #op1, Cn, Cm, #op2`, exception generation `SVC #imm16`, `HVC`, `SMC`, `BRK`, `HLT`, `DCPS1/2/3`;
  cache/TLB maintenance `IC`/`DC`/`TLBI`/`AT` via SYS encoding if straightforward with common
  named sysregs (e.g. `NZCV`, `TPIDR_EL0`, `CNTVCT_EL0`, `DAIF`, `VBAR_EL1`; unknown sysreg
  formatted as `S<op0>_<op1>_C<n>_C<m>_<op2>`).
- `packages/engine/arch.blood` (`Instruction`, `decode_aarch64`, helpers; read existing
  system coverage to avoid duplication; new file complements gaps), `aarch64_tests.blood`,
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/aarch64_system.blood`
- NEW `packages/engine/aarch64_system_tests.blood`
- NEW `docs/workstreams/WS-2.2-aarch64-system.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one AArch64 system/hint/barrier/exception instruction word at `addr`.
/// Returns `.None` for unsupported/non-system encodings.
pub fn decode_aarch64_system_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_aarch64_system(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds 4 bytes, `target` `.None`. Operand formatting matches
existing decoder style (`x0`, `#0x...`, barrier option names `sy`/`ish` etc., sysreg names
uppercase like `TPIDR_EL0` if mapped else `S3_3_C13_C0_2`).

## Work items
1. Decode hint space `0xD503201F` mask forms for NOP/YIELD/WFE/WFI/SEV/SEVL/ISB and common
   BTI/PAC hints if straightforward; return `.None` for reserved/unknown hints or emit
   documented generic? Prefer `.None` for unsupported.
2. Decode `DMB`/`DSB`/`ISB` barriers (0xD50330BF etc. masks) with 4-bit option -> name map
   (unknown option formatted numeric `#0xN`); `CLREX`.
3. Decode system register moves `MRS`/`MSR` (0xD53.../0xD51... patterns; op0 from bit 19/1
   encoding; map common sysreg names, fallback formatted `S<o0>_<o1>_C<n>_C<m>_<o2>`);
   decode `SYS`/`SYSL`, exception generation `SVC/HVC/SMC/BRK/HLT` with imm16; cache/TLB
   aliases via SYS if recognizable (otherwise generic `sys` formatting acceptable).
4. Validate fixed-bit masks; reserved/other encodings return `.None`; pure word bitfields,
   never traps.
5. Tests hand-encode real words for nop, yield, wfi, isb, dmb ish, dsb sy, clrex,
   mrs x0, tpidr_el0 (0xD53BD040) / nzcv, msr daifset? / msr tpidr_el0, x1, svc #0x0 / #0x10,
   brk #1, hlt #0, sys #0x0, c7, c0, #0x0, sysl x0, #0x0, c0, c0, #0x0, unknown sysreg fallback,
   reserved hints; assert mnemonic/operands/size/bytes/addr and `.None` for non-system words /
   truncated.

## Acceptance tests
`packages/engine/aarch64_system_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_aarch64`/disassemble/analysis (integrator later), SVE/hints full list,
full sysreg database, privilege/execution semantics.
