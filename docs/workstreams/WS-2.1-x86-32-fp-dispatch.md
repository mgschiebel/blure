# WS-2.1 — Wire x87/SSE4 fallbacks into x86-32 decode dispatch

## Goal
Extend 32-bit x86 decoding dispatch with fallbacks to the existing x87 and SSSE3/SSE4 decoders
where safe, so 32-bit images gain those instruction families without regressing existing
x8632 decoding.

## Background / references
- `packages/engine/x8632.blood` (`decode_x86_32`, explicit subset doc: x87/SSE4 unsupported
  returns `.None`; 16-bit/32-bit addressing, legacy prefixes; no REX in 32-bit mode — 0x40-0x4F
  are inc/dec and already handled there).
- `packages/engine/x86_x87.blood` (`decode_x86_x87`), `packages/engine/x86_sse_ext.blood`
  (`decode_x86_sse_ext`, which scans prefixes including REX bytes 0x40-0x4F — verify whether
  it misinterprets 0x40 as REX in 32-bit; only fallback after x8632 failure and document/test
  safe cases; 0x40-prefixed inc/dec will already be decoded by x8632 so not fallback, but an
  instruction starting with 0x40 followed by SSE opcode would be misdecoded as inc rather than
  SSE in real 32-bit anyway; okay).
- `packages/engine/dispatch_tests.blood` synthetic images/tests; `docs/BLOOD_NOTES.md`.

## File scope
- `packages/engine/x8632.blood`
- `packages/engine/dispatch_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-32-fp-dispatch.md` (this brief)

Must not edit `x86_x87.blood`/`x86_sse_ext.blood`/other existing files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken tests.

## Interfaces
No API change; `decode_x86_32` returns `.Some` for supported x87/SSSE3/SSE4 encodings that
existing decoder rejects, and existing decoded instructions remain identical.

## Work items
1. Read `decode_x86_32` failure paths (prefix/opcode helpers return None). Wrap the existing
   core decode in a private helper or call fallback when it returns `.None`: try
   `decode_x86_sse_ext(bytes, addr)` and `decode_x86_x87(bytes, addr)` (choose order and
   justify; ensure returned `Instruction` has correct bytes/size; SSE4 decoder handles 66/F2/F3
   prefixes and ModRM; x87 handles D8-DF).
2. Check `disassemble_x86_32` advaces by insn.size (it does); add tests in dispatch_tests:
   engine.decode_x86_32 on real x87 vector (`D9 E8` fld1; maybe `DD 45 F8` fld qword [ebp-8]),
   real SSSE3/SSE4 vector (`66 0F 38 00 C1` pshufb xmm0,xmm1; `66 0F 3A 0F C1 03` palignr)
   with expected mnemonic/size/operands (32-bit ModRM memory formats maybe differ from x86-64
   REX; choose register operands/no-REX); confirm existing x8632 `inc eax`/`mov eax, imm`/
   `ret`/stack instructions still decode unchanged (0x40 is inc, NOT VEX/REX).
3. Add synthetic X86 Image `engine.disassemble` test mixing normal x86-32 instruction, x87,
   SSE4; malformed/truncated bytes return None safely.
4. Run full gate.

## Acceptance tests
Expanded `packages/engine/dispatch_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
x86-32 AVX/VEX (not valid without mode support), full SSE table, analysis changes, MCP/TUI.
