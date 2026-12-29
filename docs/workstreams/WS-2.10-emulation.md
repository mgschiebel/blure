# WS-2.10 — Bounded x86-64 instruction-sequence emulation via ESIL

## Goal
Add a bounded straight-line emulator that decodes x86-64 instructions from an `Image` and
executes their lifted ESIL via `engine.lift_x86_64` + `engine.eval_esil` over an `IlState`,
stopping on unresolved/unsupported/control-flow instructions, with step/instruction caps and
result summary (register changes, final state, stop reason).

## Background / references
- `packages/engine/x86_lift.blood` (`lift_x86_64`, `lift_x86_64_at`, `.None` on unsupported),
  `packages/engine/il.blood` (`IlState`, `eval_esil`, registers/memory/flags/stack, caps),
  `packages/engine/arch.blood` (`decode_x86_64`, `disassemble_x86_64`), `x86_lift_tests.blood`,
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/emulate.blood`
- NEW `packages/engine/emulate_tests.blood`
- NEW `docs/workstreams/WS-2.10-emulation.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum EmuStop { Done, StepCap, Unsupported, DecodeError, IllegalBranch, IlError }

@derive(Eq, Show)
pub struct EmuStep {
    pub addr: u64,
    pub size: u64,
    pub mnemonic: str,
    pub esil: str,
}

@derive(Eq, Show)
pub struct EmuResult {
    pub stop: EmuStop,
    pub steps: Vec<EmuStep>,        // executed/lifted steps in order (capped)
    pub final_state: IlState,
    pub total_instructions: u64,
}

/// Executes x86-64 instructions from `img` at `start` for at most `max_steps` instructions
/// starting from `state` (caller seeded registers/memory/stack). Straight-line only:
/// stops before executing branches/calls/ret/unsupported/decode failure; records lifted ESIL
/// and state each step; error at eval_esil stops with IlError (state unchanged for failed step
/// documented: eval_esil returns new state only on success, so keep previous state).
pub fn emulate_x86_64(img: Image, start: u64, max_steps: u64, state: IlState) -> EmuResult
```
Also helper `emulate_text(img, start, max_steps, state)`? Keep main API. Rules:
- max_steps 0 returns Done? Or StepCap? Document (recommend Done with 0 steps).
- For each step: `img.read_upto(cur, 15)` -> `decode_x86_64` -> on None stop DecodeError;
  detect control-flow mnemonics (`jmp`, `jcc`, `call`, `ret`, `syscall`, `int`, `hlt`, loop*,
  `ud2` etc.) and stop IllegalBranch without executing/lifting; e.g. branch check explicit list
  or prefer lift_x86_64 returning None for them? x86_lift may support some? Inspect; require stop
  before executing control-flow even if lifter supports).
- `lift_x86_64(insn)` None -> Unsupported stop (record step? Document: steps only executed).
- `eval_esil(move state, esil)` Ok(new) -> update state, record EmuStep, cur += insn.size,
  count; total_instructions count; if count reaches max_steps and next loop not attempted ->
  StepCap? If exactly max_steps executed and end not reached, stop StepCap (document; if a
  control-flow/unsupported occurs at next instruction? loop condition stops at cap before
  fetching? Tests define behavior).
- If eval fails -> IlError stop with previous state (no partial state applied).
- Memory/register state mutates only via returned new state; track steps cap (max 4096? caller
  cap + internal hard cap e.g. 100000 instructions/total ESIL steps bounded by eval caps).
- No host calls/traps; empty/short image at start -> DecodeError; non-x86 arch images? function
  still decodes bytes as x86-64? Better require `img.info.arch is .X86_64` else DecodeError/
  Unsupported documented; tests.

## Work items
1. Define enums/structs; implement `emulate_x86_64` loop with decode/control-flow gate/lift/
   eval/step recording/state updates and stop reasons; cap handling deterministic.
2. Tests synthetic x86-64 Image with straight-line bytes: `mov rax, 5; add rax, 7` => rax=12
   steps 2 Done (need continue until end of code: define Done when next instruction decode
   fails at code end? Hmm: provide max_steps > instructions; when read/decode fails at cur
   after >=1 step or at end of section, should that be Done or DecodeError? Decide/define:
   if `img.read_upto(cur, 15)` fails (outside section) after executing at least one instruction
   => Done; if decode fails on bytes present => DecodeError; at start failure -> DecodeError.
   Document and test clearly.)
   `push`/`pop`/`sub rsp`/stack/ldr/str memory; `mov`+`xor` etc; `jmp`/`ret` stop
   IllegalBranch before execution; unsupported x87/SSE? now lifters maybe support; use an
   actual unsupported mnemonic e.g. `syscall`? control flow; `ud2` control flow; find an
   opcode lift returns None e.g. `cpuid`; max_steps cap StepCap; max_steps 0; empty/short
   image DecodeError; non-x86 arch behavior; eval error path (e.g. division by zero via
   `div`? does x86_lift support div? maybe; else test lift error somehow; if not possible
   document using invalid ESIL impossible; keep code path).
3. Assert final_state regs/memory/flags, steps addresses/sizes/mnemonics/esil strings and
   stop reasons.

## Acceptance tests
`packages/engine/emulate_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Branch/control-flow execution, calls/syscalls, per-arch emulation (AArch64/RISC-V/etc.),
symbolic execution, MCP/TUI/debugger integration, lifting coverage extension.
