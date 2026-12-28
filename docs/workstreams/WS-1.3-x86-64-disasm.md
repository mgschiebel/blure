# WS-1.3 — x86-64 disassembler core

## Goal

Implement a pure-Blood x86-64 instruction decoder in `packages/engine` that turns bytes at a
virtual address into `engine.Instruction { addr, size, bytes, mnemonic, operands }` for the
common instructions a static analyzer needs (mov/lea/arithmetic/branches/call/ret/stack/SSE
basics later), with correct instruction lengths and Intel-syntax operand formatting. This is a
foundation for analysis and the disassembly pane.

## Background / references

- Types: `Instruction` in `packages/engine/types.blood`.
- Intel SDM encoding rules: legacy prefixes, REX (40–4F), 1-byte and 0F 2-byte opcode maps,
  ModRM/SIB/displacement/immediate, 66/67/REX.W operand-size and address-size rules.
- Upstream rizin: `../cutter/rizin/librz/arch/isa/x86/` (tables and decoder behavior). Do not
  copy code verbatim; reimplement cleanly in Blood and use it as an encoding reference.
- Blood `binfmt` has an `x86_isa_scan.blood` helper; you may check it for style/insight but do
  not depend on it for decoding.

## File scope

Own:

- New files `packages/engine/arch.blood` and/or `packages/engine/arch/x86_64.blood` plus
  `packages/engine/arch/x86_64_tests.blood`.
- `packages/engine/types.blood`: additive-only if you need new instruction metadata (e.g.
  operand details) — prefer extending `Instruction` with optional/default fields or keeping it
  as-is.

Do not edit `packages/engine/bin.blood`, `packages/cutter.mcp/**`, or `packages/cutter.tui/**`.

## Interfaces

Public API (name it consistently; document in file doc comments):

```blood
/// Decodes one x86-64 instruction from `bytes` at virtual address `addr`.
pub fn decode_x86_64(bytes: [u8], addr: u64) -> Option<Instruction>

/// Disassembles up to `count` instructions starting at `addr` from the image.
pub fn disassemble_x86_64(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```

- `decode_x86_64` returns `.None` when bytes are empty/incomplete/malformed (never trap beyond
  bounds-checked indexing).
- `disassemble_x86_64` reads at most 15 bytes per instruction via `img.read_at(addr, 15)`
  (x86-64 max instruction length 15), advances by `size`, stops on unmapped bytes or `.None`
  decoding (optionally emit a `"db 0xNN"` one-byte pseudo-instruction instead; document choice).
- Operand formatting: Intel syntax (`mov rax, rbx`, `lea rax, [rip + 0x1234]`,
  `mov eax, 0x10`, `call 0x401000`, `jne 0x401020`, `ret`, `endbr64`). Use lowercase hex.
- Support at minimum for Wave 1:
  - Legacy prefixes (66, 67, F0 lock, F2/F3 rep/endbr), REX prefix, 0F two-byte opcodes.
  - `nop`/multi-byte nop, `endbr64` (F3 0F 1E FA), `syscall` (0F 05), `int3` (CC), `leave`,
    `hlt`, `ud2`.
  - `push`/`pop` (reg, imm), `mov` (reg-reg, reg-imm, load/store with ModRM, REX.W 64-bit),
    `lea`, `movzx`/`movsx`, `xchg`, `xor`, `add`/`sub`/`and`/`or`/`cmp`/`test`, `inc`/`dec`,
    `imul`, `neg`, `not`, `shl`/`shr`/`sar`.
  - `call` (rel32, r/m64, indirect), `jmp` (rel8/rel32/r/m64), `jcc` rel8/rel32,
    `ret`/`ret imm16`.
  - `mov` with RIP-relative addressing and SIB/displacement forms.
  - SSE/AVX and exotic opcodes may return `.None` (document) or be added if easy.
- Correctness: instruction length must match the encoding (addresses advance by `size`).

## Work items

1. Build a small decoder framework: byte cursor with bounds checks; prefix loop; REX
   extraction; opcode fetch; ModRM/SIB/operand decode helper; operand-size suffix mapping
   (byte/word/dword/qword registers, e.g. rax/eax/ax/al; r8–r15 with REX.R/B/X).
2. Implement the opcode groups above; prefer table-driven maps (arrays of entries or match on
   opcode bytes) that are easy to extend by later workstreams.
3. List formatting for operands: registers, immediates, memory `[base + index*scale + disp]`,
   `[rip + disp]`, segment overrides if seen (prefix 2E/36/3E/26/64/65).
4. Relative branch/call targets computed as `addr + size + rel` (display target address).
5. Tests:
   - Hand-encoded byte vectors with expected mnemonic/operands/size:
     `90` nop, `c3` ret, `55` push rbp, `48 89 e5` mov rbp, rsp, `f3 0f 1e fa` endbr64,
     `b8 78 56 34 12` mov eax, 0x12345678, `e8 00 00 00 00` call next, `eb fe` jmp self,
     `74 05` je +5, `48 8d 3d 00 00 00 00` lea rdi, [rip], `0f 05` syscall, `cc` int3,
     `48 83 ec 20` sub rsp, 0x20, `48 8b 05 10 00 00 00` mov rax, [rip+0x10], and
     ModRM/SIB cases like `48 8b 04 25 00 00 00 00` / `8b 44 24 08` (mov eax, [rsp+8]).
   - Malformed/truncated bytes return `.None` without traps (e.g. `[]`, `[0x48]`,
     `[0x0f]`, truncated ModRM).
   - A test disassembling bytes from the running process's own `/bin/ls` entry (under
     `provide { std.sys.Host }`) asserts the first instruction decodes and `size > 0`
     (don't assert exact mnemonic across distro builds unless you know the bytes).
6. Add a doc comment listing supported vs unsupported opcode coverage so analysis work knows
   what to expect.

## Acceptance tests

- `blood test packages/engine` passes, including new decoder tests and existing tests.
- `blood check` and both binary builds pass.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check packages/engine
blood test packages/engine
blood check
blood test
blood build cutter.mcp.main -o dist/cutter-mcp
blood build cutter.tui.main -o dist/cutter-tui
```

## Out of scope

- Full x86-64 opcode coverage (SSE/AVX/x87/system/special), assembler, AT&T syntax, 32-bit x86,
  other architectures, control-flow lifting.
