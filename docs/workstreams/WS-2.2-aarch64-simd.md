# WS-2.2 — AArch64 AdvSIMD vector instruction decoder depth

## Goal
Expand AArch64 Advanced SIMD (NEON) vector instruction decoding beyond the FP/SIMD foundation:
three-same arithmetic/logic, two-register misc, modified-immediate moves, vector shifts, and
across-lane reductions.

## Background / references
- ARMv8-A A64 AdvSIMD encodings:
  - data-processing three-same (`0x0E200400` masks): `and`, `bic`, `orr`, `orn`, `eor`,
    `add`, `sub`, `mul`, `mla`, `mls`, `smax`, `smin`, `umax`, `umin`, `addp`, `cmeq`,
    `cmgt`, `cmge`, `cmhi`, `cmhs`, `sqadd`/`uqadd` subset where straightforward;
  - two-register misc: `rev64`/`rev32`/`rev16`, `cnt`, `not`, `mvn`, `abs`, `neg`, `fabs`,
    `fneg`, `addp` (vector), `frint*` subset;
  - modified immediate (`MOVI`/`MVNI`/`ORR`/`BIC`/`FMOV` vector immediate, `0x0F00...`);
  - shift by immediate (`SSHLL`/`USHLL`, `SHL`, `SSHR`/`USHR`, `SRSHR`/`URSHR`,
    `SLI`/`SRI`);
  - across lanes (`ADDV`, `SMAXV`/`SminV`, `UMAXV`/`UMINV`, `FMAXV` if straightforward).
- `packages/engine/aarch64_fp.blood` already covers a smaller AdvSIMD subset; read it to
  avoid conflicts/duplicate helpers and complement it (new file must not edit existing).
- `packages/engine/arch.blood` (`Instruction`, helpers), `aarch64_fp_tests.blood` for style,
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/aarch64_simd.blood`
- NEW `packages/engine/aarch64_simd_tests.blood`
- NEW `docs/workstreams/WS-2.2-aarch64-simd.md` (this brief)

Must not edit `arch.blood`/`aarch64_fp.blood`/other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one AArch64 AdvSIMD vector instruction word at `addr`.
/// Returns `.None` for unsupported/non-SIMD encodings.
pub fn decode_aarch64_simd_word(word: u32, addr: u64) -> Option<Instruction>

/// Decodes the first 4 little-endian bytes of `bytes`; `.None` if shorter/unsupported.
pub fn decode_aarch64_simd(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size == 4`, `bytes` holds 4 bytes, `target` `.None`. Operand formatting mirrors
existing AArch64 style: `v0.4s`, `v1.8b`, `v2.2d` arrangement suffix (Q + size bits), `#0x...`
immediates, register names `v0`-`v31` for vector ops and `b/h/s/d` scalar suffix where
appropriate (`v0.16b`, `v0.8h`, `v0.4s`, `v0.2d`). Document exact covered list in header.

## Work items
1. Implement arrangement decode from Q + size fields (and per-op size validity) for covered
   families; validate reserved arrangements/lanes and return `.None`.
2. Decode three-same subset listed above with `vD.<arr>, vN.<arr>, vM.<arr>` operands
   (and two-source `addp`/`cmeq` zero forms if applicable).
3. Decode two-register misc subset, modified immediate constants (expand immediate pattern to
   readable `#0x...` or canonical immediate value; document), shift-by-immediate subset with
   bounded shift amounts, and across-lane reductions.
4. Pure word bitfield decoding (safe shifts/masks) with no traps on arbitrary words.
5. Tests hand-encode representative real words for each family (e.g. `add v0.4s, v1.4s, v2.4s`,
   `and v0.16b, v1.16b, v2.16b`, `mul v0.8h, v1.8h, v2.8h`, `not v0.16b, v1.16b`,
   `abs v0.4s, v1.4s`, `movi v0.4s, #0x1`, `shl v0.4s, v1.4s, #3`, `ushr v0.16b, v1.16b, #2`,
   `addv h0, v1.8h`, `smaxv s0, v1.4s` as covered), asserting mnemonic/operands/size/bytes/
   addr and `.None` for non-SIMD/reserved/truncated.

## Acceptance tests
`packages/engine/aarch64_simd_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into decode/disassemble/analysis, full AdvSIMD instruction table, crypto extensions,
SVE/SME, FP scalar forms (covered elsewhere), execution semantics.
