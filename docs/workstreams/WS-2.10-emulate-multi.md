# WS-2.10 — Multi-architecture straight-line ESIL emulation

## Goal
Generalize the bounded straight-line ESIL emulator beyond x86-64: add a generic driver that
decodes and lifts instructions for AArch64, ARM, Thumb, RISC-V (32/64 + RVC), MIPS and PPC
through existing decoders/lifters and steps `engine.eval_esil`, returning the same
`EmuStop`/`EmuStep`/`EmuResult` result model.

## Background / references
- `packages/engine/emulate.blood` (`EmuStop`, `EmuStep`, `EmuResult`, `emulate_x86_64`;
  read full rules/doc for Done vs DecodeError, control-flow stop list, caps/step semantics).
- `packages/engine/x86_lift.blood`, `aarch64_lift.blood`, `arm_lift.blood`, `riscv_lift.blood`,
  `mips_lift.blood`, `ppc_lift.blood` (`lift_<arch>(insn) -> Option<str>` and `lift_<arch>_at`);
  decoders (`arch.decode_aarch64`, `arm.decode_arm`/`decode_thumb`, `riscv.decode_riscv32/64`,
  `mips.decode_mips`, `ppc.decode_ppc`); `il.blood` (`IlState`, `eval_esil`).
- Control-flow mnemonics differ per arch; need per-arch stop-before-execute lists (branches,
  calls, ret, syscall/trap/exception, `ud2`/`hlt`/`brk`/`svc`/`ecall`/`syscall`, etc.);
  document exact lists and behavior.
- `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/emulate_multi.blood`
- NEW `packages/engine/emulate_multi_tests.blood`
- NEW `docs/workstreams/WS-2.10-emulate-multi.md` (this brief)

Must not edit `emulate.blood` or other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Emulates straight-line instructions for the image's architecture from `start`.
/// Supports .AArch64, .Arm, .Thumb, .Riscv32, .Riscv64, .Mips, .Ppc (and .X86_64 via
/// engine.emulate_x86_64 if desired, or `.None`/documented architecture error). Uses the
/// same stop-reason/caps semantics as emulate_x86_64; returns EmuResult from emulate.blood.
pub fn emulate_any(img: Image, start: u64, max_steps: u64, state: IlState) -> EmuResult
```
If `EmuStop`/`EmuResult` fields are in `emulate.blood` and types are public, reuse them
directly (`engine.EmuStop.DecodeError` etc.). For unsupported architectures return EmuStop
`.Unsupported` with 0 steps and unchanged state (document). For each supported arch:
- read 4 bytes (or 2+4 handling for Thumb/RVC via their decoders; use `decode_thumb` and
  `decode_riscv32/64` which already dispatch compressed/Thumb-2), decode with same-named
  decoder; control-flow pre-check on decoded mnemonic (per-arch list) -> `.IllegalBranch`
  without executing; lift with `lift_<arch>`; `.None` -> `.Unsupported`; `eval_esil` -> state
  update or `.IlError`; advance `cur += insn.size`; cap semantics matching `emulate_x86_64`
  (read `emulate.blood` header/tests and mirror exactly; e.g. Done when read beyond section
  after >=1 step, DecodeError when decode fails on present bytes/at start; max_steps 0; etc.).
- Keep helper map of arch to decoder/lifter; avoid dynamic closures if Blood types make that
  awkward—explicit if/else per arch is fine.

## Work items
1. Implement `emulate_any` dispatch + per-arch decode/control-flow gate/lift/eval/step loop
   mirroring `emulate_x86_64` semantics exactly.
2. Tests using real byte vectors from existing lifter/decoder tests for each arch
   (AArch64 `movz/add`, ARM `mov/add`, Thumb 16-bit `movs/adds`, RISC-V `addi/lui`, MIPS
   `addiu`, PPC `addi/lis`) on synthetic Images: seeded IlState -> expected registers/flags,
   steps address/size/mnemonic/esil, Done/StepCap/Unsupported/DecodeError/IllegalBranch
   cases; branch instruction stops before execution; unsupported arch (e.g. .Unknown/.Wasm)
   returns Unsupported; empty/short/truncated image; max_steps 0/cap; no traps.

## Acceptance tests
`packages/engine/emulate_multi_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Branches/control flow execution, syscalls, float/SIMD lifting/emulation, MCP/TUI/debugger
integration, modifying existing lifters/emulate.blood.
