# WS-2.1 — x86-64 disassembler completeness

## Goal
Extend the pure-Blood x86-64 decoder beyond the Wave 1 integer/control-flow core with string,
flag, system, I/O, loop/jrcxz, moffs, segment-move and a common SSE subset policy, so real
compiled code disassembles further. AVX/VEX, x87 and exotic/privileged forms stay unsupported.

## File scope
- `packages/engine/arch.blood`
- `packages/engine/arch_tests.blood`

## Work items
1. Decode string ops (`movs*`, `cmps*`, `stos*`, `lods*`, `scas*`, `ins*`, `outs*`) with `rep`/
   `repe`/`repne` prefixes and operand-size suffixes (`b`/`w`/`d`/`q`).
2. Decode flag/system helpers (`cmc`, `clc`/`stc`/`cli`/`sti`/`cld`/`std`, `sahf`/`lahf`,
   `fwait`, `xlatb`, `int`, `retf`, `iretq`, `enter`, `cpuid`, `rdtsc`/`rdmsr`/`wrmsr`, fences
   and `clflush`).
3. Decode `moffs` moves, segment moves, I/O port ops, and `loop`/`loope`/`loopne`/`jrcxz`/
   `jecxz` (relative targets populated in `Instruction.target`).
4. Decode a documented SSE subset: `movups`/`movupd`/`movss`/`movsd`, `movaps`/`movapd`,
   `movdqa`/`movdqu`, scalar/packed `add`/`sub`/`mul`/`div`/`sqrt`/`min`/`max`/`and`/`andn`/
   `or`/`xor`, `comiss`/`comisd`/`ucomiss`/`ucomisd`, `pxor`. REX.R/B extend xmm registers.
5. Keep all reads bounds-checked through `std.bytes.Reader`; malformed/truncated input returns
   `.None`.

## Acceptance tests
`blood test packages/engine` covers string/flag/system/I/O/moffs/segment/loop forms, SSE
mnemonics and operands, REX-extended xmm registers, and existing truncation tests.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
AVX/VEX encoding, x87, 32-bit x86 mode, assembler, extra syntax modes, full SSE/SSE2/SSE3/SSSE3
instruction matrix.
