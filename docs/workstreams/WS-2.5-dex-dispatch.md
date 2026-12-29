# WS-2.5 — Wire DEX/Dalvik decoder into engine dispatch

## Goal
Make DEX images actually disassemblable through the generic engine surface: include `.Dalvik`
in `arch_supports_disassembly`, dispatch `engine.disassemble` to `disassemble_dalvik`, and add
regression tests; check DEX loader section/code address mapping works with `img.read_upto`.

## Background / references
- `packages/engine/dalvik.blood` (`decode_dalvik`, `disassemble_dalvik_bytes`,
  `disassemble_dalvik(img, addr, count)`), `packages/engine/dex.blood` loader (sections,
  class_data method code symbols/addresses; check whether code bytes are mapped in sections
  so `img.read_upto` works; if some `code_item` addresses lack section mapping, document
  limitation or handle using raw data address mapping? Do not edit dex.blood; test reveals).
- `packages/engine/arch.blood` (`arch_supports_disassembly`, `disassemble` dispatch),
  `packages/engine/dispatch_tests.blood`; `packages/engine/dex_tests.blood` existing fixture
  builders; MCP `disassemble_dalvik` already exists separately; generic MCP `disassemble`
  checks `arch_supports_disassembly` then engine.disassemble (so DEX works through it too).
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/engine/arch.blood`
- `packages/engine/dispatch_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-dispatch.md` (this brief)

Must not edit `dex.blood`/`dalvik.blood`/other engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
Keep existing public API; no new structs required.
```blood
pub fn arch_supports_disassembly(arch: Arch) -> bool   // add .Dalvik
pub fn disassemble(img: Image, addr: u64, count: u64) -> Vec<Instruction> // .Dalvik -> disassemble_dalvik
```
Potential issue: `dex.blood` may not map code bytes as sections; if `disassemble_dalvik` returns
empty for a loaded synthetic DEX, inspect dex.blood to understand section layout/addresses and
adjust only arch.blood tests/expectations accordingly; do not modify dex loader. If DEX code
addresses are raw file offsets not covered by sections, document and still add arch support;
tests should exercise `decode_dalvik` + generic dispatch using a synthetic `Image` with a
mapped section (like other dispatch tests) if loaded DEX image can't map code. Prefer verifying
against actual generated DEX fixture from `tests/generate_corpus.py` (`dex_valid.bin`, code
section layout) with `Image.from_bytes` and `disassemble` if entry/section supports it.

## Work items
1. Update `arch_supports_disassembly` to include `.Dalvik`.
2. Add `.Dalvik` branch in `disassemble` calling `disassemble_dalvik`.
3. Add dispatch tests: `.Dalvik` arch_supports true; synthetic Image (or DEX fixture) with
   Dalvik bytecode in a mapped section disassembles via `engine.disassemble` (instructions
   with size/mnemonic/operands/bytes), count cap, empty/out-of-range returns empty; ensure
   existing architectures unaffected.
4. If MCP generic `disassemble` behavior changes? (It checks arch_supports_disassembly; test in
   tools_tests maybe not needed but note).

## Acceptance tests
Expanded `packages/engine/dispatch_tests.blood`; `blood test` full pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DEX loader code-section redesign, Dalvik analysis/function discovery (anal.blood), MCP/TUI
changes, Dalvik try/catch/debug integration.
