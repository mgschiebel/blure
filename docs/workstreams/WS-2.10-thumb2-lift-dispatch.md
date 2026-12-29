# WS-2.10 — Wire Thumb-2 lifter into Thumb lift dispatch

## Goal
Make `engine.lift_arm_at` (and therefore MCP `lift_instruction`) handle 32-bit Thumb-2
instructions by falling back to `thumb2_lift` when `arm_lift`'s Thumb path returns `.None` or
the decoded instruction is 32-bit; keep existing 16-bit Thumb/ARM behavior unchanged.

## Background / references
- `packages/engine/arm_lift.blood` (`lift_arm`, `lift_thumb`, `lift_arm_at`; read full file:
  how `lift_arm_at` dispatches `.Arm`/`.Thumb`, decodes via `decode_arm`/`decode_thumb`,
  and calls lifters; note decode_thumb handles 16-bit and existing BL 32-bit; numeric Thumb-2
  32-bit returns insn.size==4).
- `packages/engine/thumb2_lift.blood` (`lift_thumb2`, `lift_thumb2_at`; read exact API),
  `dispatch_tests.blood`/`thumb2_lift_tests.blood` for vectors/tests.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/engine/arm_lift.blood`
- NEW `packages/engine/arm_lift_dispatch_tests.blood`
- NEW `docs/workstreams/WS-2.10-thumb2-lift-dispatch.md` (this brief)

Must not edit `thumb2_lift.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken tests.

## Work items
1. Read arm_lift.blood and thumb2_lift.blood. In `lift_arm_at` for `.Thumb`: after decoding
   `insn` via `decode_thumb`, if `insn.size == 4` or `lift_thumb(insn)` returns `.None`, try
   `lift_thumb2(insn)` (avoid double-lifting/odd semantics; document precedence) before
   returning `.None`. Also consider exporting/adding a helper if `lift_arm_at` only accepts
   img/addr; no signature change required.
2. Check whether `lift_arm_at` uses `lift_thumb2_at` re-decoding; ensure `.None` for
   unsupported/undecodable and no infinite loop; if `thumb2_lift` provides `lift_thumb2(insn)`
   reuse decoded instruction rather than re-decoding.
3. Add new `packages/engine/arm_lift_dispatch_tests.blood` tests using real Thumb/Thumb-2
   vectors from arm_lift_tests/thumb2_lift_tests: synthetic Thumb Image with 16-bit instruction
   (existing lift works), 32-bit Thumb-2 `movw r0, #0x1234`/`ldr.w` (now lifts via
   lift_arm_at), unsupported/branch 32-bit still `.None` or documented, ARM32 behavior
   unchanged, empty/short bytes `.None`; run `eval_esil` on lifted output to verify registers.
4. Also check MCP `lift_instruction` for `.Thumb`: it calls engine.lift_arm_at so should inherit;
   no MCP edits needed (do not edit MCP).

## Acceptance tests
`packages/engine/arm_lift_dispatch_tests.blood` + full `blood test` pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Editing thumb2_lift/arm.blood, new instructions, MCP/TUI changes, branch modeling.
