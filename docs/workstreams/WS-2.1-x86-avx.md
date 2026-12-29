# WS-2.1 — x86-64 AVX/VEX decoder foundation

## Goal
Decode common AVX/AVX2 (VEX-encoded) x86-64 instructions into the existing `Instruction` model,
extending the decoder breadth without touching the legacy decoder dispatch yet.

## Background / references
- Intel SDM VEX 2-byte (`C5`) and 3-byte (`C4`) prefix format, maps `0F`, `0F38`, `0F3A`.
- `packages/engine/arch.blood` — `Instruction { addr, size, bytes, mnemonic, operands, target }`,
  `decode_x86_64`, and x86 ModRM/SIB/register helpers (private helpers in the same `engine`
  namespace are reusable; read before writing).
- `packages/engine/arch_tests.blood` for decoder test style; `docs/BLOOD_NOTES.md` for syntax
  and bounds rules.

## File scope
- NEW `packages/engine/x86_avx.blood`
- NEW `packages/engine/x86_avx_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-avx.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one VEX-encoded x86-64 instruction at the start of `bytes`.
/// Returns `.None` for non-VEX bytes, unsupported maps/opcodes or truncated operands.
pub fn decode_x86_avx(bytes: [u8], addr: u64) -> Option<Instruction>
```
Coverage target (document exact list in header):
- 2-byte VEX (`C5`) and 3-byte VEX (`C4`) prefix parsing: `R/X/B`, `mmmmm` map, `W`, `vvvv`,
  `L`, `pp`; reject unsupported map values and reserved encodings safely.
- ModRM/SIB/disp/imm decoding with VEX prefix register extension; operand widths and
  `xmm`/`ymm` naming from `L`; 64-bit operand size handling where relevant.
- Common AVX moves/arithmetic/logic:
  `vmovaps`, `vmovups`, `vmovapd`, `vmovupd`, `vmovdqa`, `vmovdqu`, `vmovss`, `vmovsd`,
  `vmovd`, `vmovq`, `vpxor`, `vpand`, `vpor`, `vpaddb`, `vpaddd`, `vpsubb`, `vpsubd`,
  `vpmulld`, `vaddps`, `vaddpd`, `vsubps`, `vsubpd`, `vmulps`, `vmulpd`, `vdivps`, `vdivpd`,
  `vxorps`, `vxorpd`, `vandps`, `vorps`, `vzeroupper`, `vzeroall`,
  `vpbroadcastd`, `vbroadcastss`, `vperm2f128`, `vextractf128`/`vinsertf128` (or subset),
  `vfmadd*` (FMA3 map 0F38, if straightforward).
- VEX immediate forms on map `0F3A` (e.g. `vperm2f128`, `vpalignr`, `vshufps`) with bounded
  `imm8` read.
- All reads bounds-checked; max instruction size 15 bytes; return `.None` on truncation,
  >15 bytes, invalid prefixes, or unsupported opcode.
- `decode_x86_avx` must never trap on any `[u8]`/addr.

## Work items
1. Parse VEX prefix bytes, validate map/pp/L and compute prefix length.
2. Reuse or write bounded ModRM/SIB/disp helpers producing AT&T-ish operand text consistent with
   `decode_x86_64` (`dest, src`; memory `[rax + 0x10]`, RIP-relative as `[rip + 0x...]`).
3. Implement the listed instruction groups with mnemonic + operand formatting; include `W`
   handling where it changes width; set `target` `.None` for these non-branch forms.
4. Tests decode hand-picked real byte encodings (compile/assemble mentally or use known opcodes;
   do not depend on clang at test time) for 2-byte and 3-byte VEX, xmm/ymm forms, ModRM memory
   forms, immediate forms, `vzeroupper` (`C5 F8 77`), and assert mnemonic/operands/size/bytes.
   Add malformed/truncated/non-VEX cases returning `.None`.

## Acceptance tests
`packages/engine/x86_avx_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `engine.disassemble`/`anal.blood`, EVEX/AVX-512, full AVX opcode table, x87,
destination/RIP-relative xref integration.
