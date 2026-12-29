# WS-2.1 — x86-64 SSSE3/SSE4 decoder extension

## Goal
Decode common SSSE3/SSE4.1/SSE4.2 x86-64 instructions into the existing `Instruction` model,
extending the SSE/SSE2 subset already in `packages/engine/arch.blood`.

## Background / references
- Encodings use mandatory 66/F2/F3 prefixes + 0F/0F38/0F3A opcode maps + ModRM(/SIB/disp/imm),
  REX extension; `x86_decode_modrm`/register helpers in `arch.blood` are private same-namespace
  helpers to reuse if compatible.
- Target subset: SSSE3 `pshufb`, `pmaddubsw`, `pabsb/w/d`, `psignb/w/d`, `palignr`, `phadd*`,
  `phsub*`; SSE4.1 `pblendvb`/`blendvps`/`blendvpd`, `pmulld`, `pminuw/ud`, `pmaxuw/ud`,
  `pcmpeqq`, `pcmpgtq`, `ptest`, `roundps/pd/ss/sd`, `dpps/dppd`, `insertps`, `extractps`,
  `packusdw`, `pmovsx*/pmovzx*`; SSE4.2 `crc32`, `pcmpistri`/`pcmpestri` subset; SSE4 popcnt if
  not already covered.
- `packages/engine/arch.blood`, `packages/engine/arch_tests.blood` style, `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/x86_sse_ext.blood`
- NEW `packages/engine/x86_sse_ext_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-sse-ext.md` (this brief)

Must not edit `arch.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes one SSSE3/SSE4 x86-64 instruction from the start of `bytes`.
/// Returns `.None` for non-matching/unsupported/truncated bytes.
pub fn decode_x86_sse_ext(bytes: [u8], addr: u64) -> Option<Instruction>
```
`Instruction.size` is actual consumed bytes (max 15), `bytes` is the consumed slice,
`mnemonic`/`operands` match existing AT&T-ish style (`dest, src`, memory `[rax + 0x10]`,
RIP-relative `[rip + 0x...]`), `target` `.None`.

## Work items
1. Implement bounded private prefix/REX scan (66/F2/F3/REX), 0F/0F38/0F3A map selection and
   ModRM/SIB/disp/imm decoding with xmm register names + memory formatting (reuse arch.blood
   helpers if accessible; otherwise self-contained helpers with the same operand formatting).
2. Decode the target instruction subset with correct mandatory-prefix/opcode disambiguation and
   immediate counts (0/1 byte where required); length/prefix combos that don't match return
   `.None` (do not misdecode unrelated legacy instructions).
3. Reject >15-byte/truncated/unsupported encodings, never trap on arbitrary bytes/addr.
4. Tests decode hand-picked real byte sequences for each opcode family (e.g. `66 0F 38 00 C1`
   pshufb xmm0,xmm1; `66 0F 3A 0F C1 03` palignr xmm0,xmm1,3; `66 0F 38 40 C1` pmulld;
   `66 0F 38 17 C1` ptest; `F2 0F 38 F1 01` crc32 eax,dword [rcx]; memory/RIP-relative forms),
   assert mnemonic/operands/size/bytes and malformed/non-matching bytes -> `.None`.

## Acceptance tests
`packages/engine/x86_sse_ext_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `decode_x86_64`/`disassemble`/analysis, AVX/EVEX, full SSE4 table, FP semantics.
