# WS-2.3 — 32-bit x86 (IA-32) decoder

## Goal
A pure-Blood 32-bit x86 decoder (`engine.decode_x86_32` / `engine.disassemble_x86_32`) that
decodes the forms found in real i386 binaries — prologues/epilogues, ModRM/SIB and absolute
memory operands, branches and calls with targets, group/shift/string/system instructions and the
common SSE subset — in the repo's Intel-syntax style, with truncated or unsupported bytes
returning `.None` instead of trapping.

## Background / references
- `packages/engine/arch.blood` — x86-64 decoder; same operand formatting (lowercase mnemonics,
  `operands` text, `target: Option<u64>` for direct transfers).
- `packages/engine/types.blood` — frozen `Instruction`/`Image` model.
- rizin/cutter `librz/arch/isa/x86` as behavioral reference; test vectors assembled with
  `clang --target=i386-linux-gnu -m32` and cross-checked with `llvm-objdump -d`.

## File scope
- `packages/engine/x8632.blood` (new)
- `packages/engine/x8632_tests.blood` (new)
- this brief

No shared engine files are touched: generic dispatch (`engine.disassemble`,
`arch_supports_disassembly`), analysis blocks/xrefs, ELF32 arch mapping and TUI arch display are
integrated by the integrator in a follow-up change.

## Interfaces
```blood
pub fn decode_x86_32(bytes: [u8], addr: u64) -> Option<Instruction>
pub fn disassemble_x86_32(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```
`Instruction.addr/size/bytes/mnemonic/operands/target` follow the x86-64 conventions. Direct
`call`/`jmp`/`Jcc`/`loop` set `target`; indirect `FF /2` and `/4` do not.

## Work items
1. Prefix loop: `0x66`, `0x67`, `0xF0`, `0xF2`/`0xF3`, segment (`2E/36/3E/26/64/65`). No REX:
   `0x40..0x4F` are `inc`/`dec` reg in 32-bit mode.
2. Arithmetic group `00..3D` (r/m↔reg, accumulator immediates), `80/81/82/83` group1,
   `F6/F7` group3, shift group `C0/C1/D0/D1/D2/D3`, `FE`/`FF` groups (`/0 /1 /2 /4 /6`).
3. Stack/transfer: `push`/`pop` reg, imm8/imm32, moffs `A0..A3` (32-bit, 16-bit under `0x67`),
   `mov` r/m+imm, `lea`, `xchg`/`nop`/`pause`, `enter`/`leave`, `ret`/`ret imm16`/`retf`,
   `pushad`/`popad`, segment push/pop and `mov` with segment registers.
4. Control flow: `call rel32`, `jmp rel32`, `jmp rel8`, short `Jcc 70..7F`, near `Jcc
   0F 80..8F`, `loop*`/`jecxz`/`jcxz`, indirect `call`/`jmp`/`push`/`pop`.
5. `0F` basics: `movzx`/`movsx`, `cmovcc`, `setcc`, `bt/bts/btr/btc` (reg and imm8), `imul`,
   `bsf`/`bsr`/`tzcnt`/`lzcnt`/`popcnt`, `shld`/`shrd`, `cmpxchg`/`xadd`/`cmpxchg8b`, fences,
   `bswap`, `cpuid`, `rdtsc`, `sysenter`/`sysexit`/`syscall`/`sysret`, `endbr32`, `ud2`,
   and a common SSE/SSE2 subset (`movss`/`movsd`/`movups`/`movupd`/`movaps`/`movapd`,
   `movdqa`/`movdqu`, `movd`, packed/scalar arithmetic, `comiss`/`ucomiss`, `pxor`).
6. Addressing: 32-bit ModRM/SIB with `[base + index*scale + disp]`, absolute `[disp32]` for
   mod=0 rm=5 (never RIP-relative), no base for SIB base=5, and 16-bit addressing
   (`[bx+si]`, `[bp+di]`, absolute `disp16`) under `0x67`.
7. Bounds-check every read via `std.bytes.Reader`; truncated input, x87/MMX/far-transfer/VEX
   opcodes return `.None`; `disassemble_x86_32` reads `img.read_upto(addr, 15)`, stops at the
   first undecodable instruction and respects `count`.

## Acceptance tests
`x8632_tests.blood`:
- prologue/epilogue, arithmetic/group/shift, inc/dec reg (no REX), imul forms, push/pop/mov imm;
- ModRM/SIB, index-only, scaled index + disp32, absolute `[disp32]`, `fs:` moffs, 16-bit
  addressing and 16-bit operand forms;
- direct branches/calls with `target`, indirect `FF /2 /4 /6` without, `jecxz`/`jcxz`;
- string/flag/system/`0F` instructions and the SSE subset;
- truncated/unsupported byte sequences return `.None` (including prefix-only input);
- generic `disassemble_x86_32` on a synthetic `Image` (count limit, end of section, stop at
  first undecodable byte) and a full compiled i386 function body assembled with clang.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`.

## Out of scope
x87/MMX/VEX-AVX, far transfers, 16-bit/real-mode decoding, step prefixes, privileged forms
(`lgdt`/`mov cr`), full SSE2/SSSE3/SSE4 matrix, assembler, calling-convention/variable recovery,
and the generic dispatch/analysis/ELF/TUI integration (integrator follow-up).
