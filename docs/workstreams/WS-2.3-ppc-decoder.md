# WS-2.3 — PowerPC 32/64 common decoder

## Goal
Add a pure-Blood little-endian PowerPC decoder covering common integer/load-store/compare/
branch/rotate-free X-form ops, wire it into generic disassembly, ELF32/ELF64 mapping,
analysis blocks/xrefs and TUI arch recognition.

## File scope
- `packages/engine/ppc.blood` (new), `ppc_tests.blood` (new)
- `packages/engine/{arch,bin,anal,formats_tests,anal_tests}.blood`
- `packages/blure.tui/{app,app_tests}.blood`
- `docs/*`, `README.md`

## Work items
1. Decode D-form addi/addis/li/lis, immediates (`mulli`, `subfic`, `addic*`), logical
   immediate (`ori`/`oris`/`xori`/`xoris`/`andi.`/`andis.`), compare immediate, loads/stores
   (`lwz`/`lbz`/`lhz`/`lha`/`ld` and `stw`/`stb`/`sth`/`std` with update forms), `nop`.
2. Decode branches: `b`/`bl`/`ba`/`bla` relative/absolute targets, `bc`/`bt`/`bf` (+link)
   with sign-extended BD, XL-form `bclr`/`blr`/`bclrl`/`blrl` and `bcctr`/`bctr`/`bctrl`.
3. Decode X-form arithmetic/logical/shift/compare ops with Rc record suffix (`.`), plus
   correct operand field ordering (logical/shift dest in rA field).
4. Map `EM_PPC64` in ELF64, dispatch `disassemble` for `Arch.Ppc`, classify PPC call/jump/
   branch/return mnemonics in analysis and recognize `ppc` in TUI.
5. Tests use clang/llvm-objdump ppc64le vectors, malformed/unsupported inputs, ELF32 PPC
   mapping and synthetic PPC analysis blocks.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Big-endian PowerPC, rotates/bitfield MD-form ops (some clang pseudo-ops), indexed loads/stores,
altivec/VSX/SPE, FPU/system/privileged ops, assembler, calling-convention recovery.
