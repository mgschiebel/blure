# WS-2.10 — ARM32/Thumb instruction → ESIL lifter foundation

## Goal
Lift decoded ARM32 and Thumb instructions into ESIL expressions executable by
`engine.eval_esil`, complementing `x86_lift.blood` and `aarch64_lift.blood`.

## Background / references
- `packages/engine/arm.blood` (`decode_arm`, `decode_thumb`, `Instruction` operand style
  `r0`-`r12`, `sp`, `lr`, `pc`, `#imm`, `[r0, #4]`; register lists `{r4, lr}`).
- `packages/engine/il.blood` (`IlState`, `eval_esil` grammar, token/step caps),
  `packages/engine/x86_lift.blood`, `packages/engine/aarch64_lift.blood` for style/tests.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/arm_lift.blood`
- NEW `packages/engine/arm_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-arm-lift.md` (this brief)

Must not edit `arm.blood`, `il.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded ARM32 instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_arm(insn: Instruction) -> Option<str>

/// Lifts one decoded Thumb (16/32-bit) instruction to ESIL; `.None` when unsupported.
pub fn lift_thumb(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img` (ARM or Thumb arch dispatch).
pub fn lift_arm_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact covered list + width policy in header):
- moves/arithmetic/logic: `mov`/`mvn`, `add`/`sub`/`adds`/`subs` (reg/imm/`#0`),
  `and`/`orr`/`eor`/`bic`, `lsl`/`lsr`/`asr`/`ror` immediate shifts, `cmp`/`cmn`/`tst`/`teq`,
  `mul`/`neg` if decoded
- load/store: `ldr`/`str` (word/byte) with `[base, #imm]` / `[base]` where practical;
  `ldrb`/`strb`, `ldrh`/`strh` if straightforward; `push`/`pop`/`stm`/`ldm` subset if
  practical
- `nop`/`bx lr`/`b`/`bl`/branches return `.None` unless minimal documented expression
- Width/register policy: ESIL registers named as decoder emits (`r0`-`r12`, `sp`, `lr`, `pc`);
  `pc` is caller-updated; document byte order (little-endian) and temp register names used
  for multi-byte memory ops (keep token length <= 64 and expression under `MAX_IL_STEPS`).

## Work items
1. Bounded operand splitting/parsing helpers (top-level commas respecting `{}`/`[]`, `#imm`
   decimal/hex/negative, `[base, #imm]`/`[base]`, register lists) with length caps and `.None`
   on malformed/unknown operands.
2. Implement handlers for `lift_arm` supported subset building ESIL compatible with
   `eval_esil` (assignments `r0,1,=`, `+=`, arithmetic ops, byte memory `[ADDR]` loads/stores
   via shift/or loops or documented single-byte for byte ops); handle `s` flag suffix as
   documented (flags updated via arithmetic ops naturally).
3. Implement `lift_thumb` for the common 16-bit Thumb forms (`movs`/`adds`/`subs`/`ldr`/`str`/
   `push`/`pop`/`cmp`/`lsls`/`lsrs` etc.) reusing shared helpers; `.None` for 32-bit Thumb-2
   unless straightforward.
4. `lift_arm_at`: dispatch by `img.info.arch` (`.Arm` uses `decode_arm`, `.Thumb` uses
   `decode_thumb`), read bounded max instruction bytes (4), call decoder then lifter.
5. Tests decode real ARM/Thumb byte vectors via `decode_arm`/`decode_thumb`, pass lifted
   expressions to `eval_esil` on seeded `IlState` (check registers/flags/memory), and assert
   unsupported/malformed operands return `.None` without traps; include `lift_arm_at` on
   synthetic Image.

## Acceptance tests
`packages/engine/arm_lift_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Other arch lifters, Thumb-2 wide/VFP/NEON lifting, branch/control-flow modeling, syscalls,
MCP/TUI/decompiler integration.
