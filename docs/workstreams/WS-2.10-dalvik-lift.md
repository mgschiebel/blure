# WS-2.10 — Dalvik bytecode → ESIL lifter foundation

## Goal
Lift common Dalvik instructions (from the existing `dalvik.blood` decoder output) into ESIL
expressions executable by `engine.eval_esil`, completing lifter coverage for decoded formats.

## Background / references
- `packages/engine/dalvik.blood` (`decode_dalvik`, `Instruction` operand text formats e.g.
  `v0, v1`, `v0, #0x1`, `v0, v1, v2`, const-string/field/invoke indices; read tests
  `dalvik_tests.blood` for exact operand strings/sizes).
- `packages/engine/il.blood` (`IlState`, `eval_esil` caps), existing lifters (`x86_lift.blood`,
  `aarch64_lift.blood`, `arm_lift.blood`, `riscv_lift.blood`, `mips_lift.blood`, `ppc_lift.blood`)
  for style/temp policy.
- `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dalvik_lift.blood`
- NEW `packages/engine/dalvik_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-dalvik-lift.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded Dalvik instruction to an ESIL expression for eval_esil.
/// Returns `.None` for unsupported mnemonics/operands/control flow (never traps).
pub fn lift_dalvik(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from a DEX/Dalvik image
/// (.Dalvik via decode_dalvik/img.read_upto; `.None` otherwise/undecodable).
pub fn lift_dalvik_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact list/temp/width policy):
- `move`/`move-object`/`move/from16`/`move/16`/`move-wide` (reg/reg, immediate?) register
  copies; `move-result*` documented `.None` or copy from fixed temp? Prefer `.None` (needs
  invoke/call context).
- `const/4`/`const/16`/`const`/`const/high16`/`const-wide*` constants (literal parsing incl
  negative/high16 shift? match decoder operand text: inspect `dalvik.blood` for how literals
  rendered; implement accordingly; document const-wide limited to u64 low bits).
- arithmetic/logic 2-addr/3-addr forms with register operands: `add-int`, `sub-int`,
  `mul-int`, `div-int`, `rem-int`, `and-int`, `or-int`, `xor-int`, `shl-int`, `shr-int`,
  `ushr-int`, `add-long`, etc. (subset listed in dalvik decoder); `add-int/lit8`/`lit16`
  immediate forms; `neg-int`/`not-int` unary.
- `return*`/branches/`if-*`/`goto*`/`throw`/`invoke-*`/`filled-new-array` return `.None`
  (control flow/calls documented).
- `cmp`/`int-to-long`/conversions maybe `.None` if operand semantics awkward; document.
- Register naming match decoder operand names (`v0` etc.); ESIL names must be valid tokens
  (letters/digits/underscore; `v0` okay). For 2-addr forms `add-int v0, v1` = `v0 = v0 + v1`;
  3-addr `add-int v0, v1, v2` = `v0 = v1 + v2`; literal forms accordingly. Note ESIL `eval_esil`
  arithmetic operates u64; document 32-bit wrap differences (masking not required).

## Work items
1. Read dalvik.blood/tests for exact mnemonic/operand strings and instruction sizes; implement
   bounded comma operand parser + literal parser.
2. Implement handlers building ESIL (assignments, additions/subtractions/bitwise/shifts,
   unary neg/not, constants) using `eval_esil` grammar; ensure tokens <= MAX_IL_TOKEN.
3. `lift_dalvik_at`: require img.info.arch `.Dalvik`; read up to 16? `dalvik.blood` max bytes
   maybe use read_upto(addr, 16); decode_dalvik; lift_dalvik.
4. Tests decode real byte sequences via `decode_dalvik` (`const/4 v0, #0x5`, `move v1, v0`,
   `add-int v0, v1`, `add-int v0, v1, v2`, `add-int/lit8 v0, v1, #0x3`, `sub-int`, `and-int`,
   `or-int`, `xor-int`, `shl-int`, `neg-int`, `not-int`, const/16/const/high16) and run
   eval_esil seeded state asserting registers; unsupported branches/invokes/returns -> `.None`;
   malformed operands/truncated -> `.None`; `lift_dalvik_at` synthetic Dalvik Image.

## Acceptance tests
`packages/engine/dalvik_lift_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Field/array/string/invoke lifting, object model, branch/control-flow execution, try/catch,
MCP/TUI/decompiler integration.
