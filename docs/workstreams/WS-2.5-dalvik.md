# WS-2.5 — Dalvik bytecode decoder foundation

## Goal
Decode Dalvik (DEX `code_item`) bytecode instructions into the existing `Instruction` model,
covering common 16-bit code units and variable-length operands (registers, literals, branches,
method/type/string indices, invoke/return/array/field ops).

## Background / references
- Dalvik bytecode format: 16-bit little-endian code units; low 8 bits opcode, high 8 bits
  operand count (some opcodes have no payload count or format-specific). Reference:
  Android DEX instruction formats (10x/11n/11x/12x/21c/21t/22c/22t/22x/23x/31i/35c/3rc/51l...).
- `packages/engine/dex.blood` (loader), `packages/engine/types.blood` (`Instruction`),
  `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/dalvik.blood`
- NEW `packages/engine/dalvik_tests.blood`
- NEW `docs/workstreams/WS-2.5-dalvik.md` (this brief)

Must not edit `dex.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one Dalvik instruction at the start of `bytes` (one or more 16-bit units).
/// `addr` is the byte offset/address of the first code unit. Returns `.None` on
/// truncated/unsupported/invalid opcodes.
pub fn decode_dalvik(bytes: [u8], addr: u64) -> Option<Instruction>

/// Disassembles up to `count` consecutive Dalvik instructions from `bytes`.
/// Stops on truncation/undecodable opcode; instruction sizes are byte counts (2 * units).
pub fn disassemble_dalvik_bytes(bytes: [u8], addr: u64, count: u64) -> Vec<Instruction>

/// Disassembles instructions within an image address range (same section bounds as
/// `Image.read_upto`), using `addr` as the starting virtual address.
pub fn disassemble_dalvik(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```
Operand formatting: decimal registers `v0`, literals as plain signed decimal or `#<hex>` for
branches (document choice), target set for relative branches (`goto`, `if-*`, `packed-switch`,
`sparse-switch` relative offsets scaled by code-unit size; branch target computation documented).

## Work items
1. Bounded code-unit reader and signed/unsigned 16/32/64-bit operand extraction; max instruction
   length (e.g. 5 code units for `const-wide`/`invoke-range`/`filled-new-array`) and bounds checks.
2. Decode common opcode families with accurate sizes:
   - no-operand/return/throw/const: `nop`, `move*`, `move-result*`, `return*`, `throw`,
     `const/4`, `const/16`, `const`, `const/high16`, `const-wide*`, `const-string*`,
     `const-class`, `monitor-*`, `check-cast`, `instance-of`, `array-length`, `new-*`,
     `fill-array-data`;
   - arithmetic/logic/conversion 12x/22c/23x forms (`add-int`, `sub-*`, `mul-*`, `div-*`,
     `rem-*`, `and/or/xor-*`, `shl/shr/ushr-*`, `neg/not-*`, `int-to-*`, etc. subset);
   - branches/switch: `goto`, `goto/16`, `goto/32`, `if-*` (22t), `if-*z` (21t),
     `packed-switch`, `sparse-switch`; `target` relative to instruction address per Dalvik spec;
   - fields/types/invoke: `iget*/iput*/sget*/sput*`, `invoke-*`, `invoke-*/range`,
     `new-instance`, `new-array`, `filled-new-array*`.
3. Multi-unit operand order per Dalvik (little-endian code units combined high/low);
   reject invalid register counts in `35c` nibble packing >5 or trailing unit issues by `.None`.
4. Tests hand-build code-unit byte arrays for representative opcodes from each family (including
   `const/4`, `const-string` 21c, 23x add-int, 22t if-eq branch, 31i const, 35c invoke-virtual,
   return-void, packed-switch, const-wide 51l), assert mnemonic/operands/size/bytes/target and
   malformed truncation returns `.None` without trapping.

## Acceptance tests
`packages/engine/dalvik_tests.blood` covering item 4, plus a synthetic `Image` if used for
`disassemble_dalvik`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DEX try/catch payload decoding, debug info, full opcode table beyond listed families, wiring
into `engine.disassemble`/`anal.blood`/MCP/TUI, writing back to DEX files.
