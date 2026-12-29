# WS-2.1 — Wire x86 32-bit decoder into engine dispatch and analysis

## Goal
Make 32-bit x86 images (ELF32 `Arch.X86` etc.) disassemblable and analyzable through the
generic engine surface: `arch_supports_disassembly(.X86)`, `engine.disassemble` -> x8632
decoder, and `engine.analyze` functions/blocks/Jump/CondJump/Data xrefs for x86-32.

## Background / references
- `packages/engine/x8632.blood` (`decode_x86_32`, `disassemble_x86_32`, Intel-syntax operand
  text e.g. `mov eax, dword [ebp - 4]`, absolute `[disp32]`, target addresses on calls/jumps).
- `packages/engine/arch.blood` (`arch_supports_disassembly`, `disassemble` dispatch),
  `packages/engine/anal.blood` (per-arch decode/block/xref helpers; read all arch branches
  carefully especially x86-64 main heuristic/indirect xrefs; add `.X86` analogous helpers).
- `packages/engine/elf32.blood` maps machine 3 -> `Arch.X86`; `packages/engine/dispatch_tests.blood`
  existing synthetic Images style; `docs/BLOOD_NOTES.md`.
- `packages/blure.mcp` `disassemble` tool checks `arch_supports_disassembly`; generic
  `list_functions`/`analyze` calls engine.analyze, so wiring yields MCP/TUI support.

## File scope
- `packages/engine/arch.blood`
- `packages/engine/anal.blood`
- `packages/engine/dispatch_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-32-integration.md` (this brief)

Must not edit `x8632.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces
No public API changes; extend generic behavior:
- `arch_supports_disassembly(.X86) == true`.
- `disassemble(img, addr, count)` for `.X86` uses `disassemble_x86_32` (or equivalent
  `decode_x86_32` loop using `img.read_upto` max 15 bytes; advance insn.size).
- `analyze(img)` for `.X86`: discover functions (entry + call targets + symbols? match existing
  x86-64 analysis heuristics: scan executable sections from entry/symbols, call targets as
  functions) with basic blocks split on branches/call/ret/conditional jump, and xrefs
  Call/Jump/CondJump from decode `target` fields; guard caps like existing arches; no infinite
  loops on malformed bytes; empty/no-sections safe. Keep Dalvik and all existing arch paths
  unchanged.

## Work items
1. arch.blood: add `.X86` to supports/disassemble dispatch; confirm `disassemble_x86_32`
   uses `Image.read_upto`/section bounds and stops safely; add dispatch tests with synthetic
   ELF32/X86 Image bytes (`push ebp; mov ebp, esp; mov eax, 1; ret`, relative call/jmp,
   `mov eax, [ebp - 4]`) asserting size/mnemonic/operands and count/out-of-range caps.
2. anal.blood: add `.X86` decode-at/range helpers mirroring x86-64 where operand formatting
   is compatible (instruction `target` on call/jmp/jcc, ret detection); route top-level
   `analyze` dispatch to x86-32 analysis; reuse existing generic helpers/structures if
   arch-agnostic (inspect file: many helpers may take decode function or have if/else arch
   branches; add `.X86` consistently to target/xref/indirect data helper branches where safe).
3. Tests in dispatch_tests.blood: engine.disassemble x86-32 synthetic image; engine.analyze
   returns functions with blocks/xrefs for synthetic code containing a function and
   conditional jump/call; malformed/truncated bytes stop without traps; existing arch tests
   untouched.

## Acceptance tests
Expanded `packages/engine/dispatch_tests.blood`; full `blood test` pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
x86-32 `analyze` indirect call resolution/GOT/switch tables, x87/SSE4 fallback for x86-32,
16-bit real-mode, MCP/TUI code changes.
