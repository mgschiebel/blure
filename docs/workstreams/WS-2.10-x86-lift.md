# WS-2.10 — x86-64 instruction → ESIL lifter foundation

## Goal
Lift decoded x86-64 instructions into ESIL expressions that the existing `engine.eval_esil`
VM can execute, giving emulation/decompiler work a reusable per-instruction translator.

## Background / references
- `packages/engine/arch.blood` (`decode_x86_64`, `Instruction { addr, size, bytes, mnemonic,
  operands, target }`; operand text format e.g. `"rax, [rip + 0x10]"`, `"rbp, rsp"`,
  `"rsp, 0x20"`, `"rax, rbx"`).
- `packages/engine/il.blood` (`IlState`, `eval_esil`: registers, byte memory `[ADDR]`,
  assignments `rax,42,=`, `+=`, `-=`, stack ops `$`/`dup`/`pop`/`swap`, arithmetic, `?{ }`).
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds checks), `docs/DECISIONS.md` (native Blood).
- Note: `il.blood` memory is byte-addressed and registers are 64-bit u64; keep lifting
  semantics simple and documented (little-endian 8-byte loads/stores via byte loop).

## File scope
- NEW `packages/engine/x86_lift.blood`
- NEW `packages/engine/x86_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-x86-lift.md` (this brief)

Must not edit `arch.blood`, `il.blood`, `types.blood`, other shared engine files, MCP/TUI
packages, `README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never panics).
pub fn lift_x86_64(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img` (`.None` when undecodable).
pub fn lift_x86_64_at(img: Image, addr: u64) -> Option<str>
```
Minimum supported subset (document exact covered list in the file header comment):
- `nop` (empty/no-op expression acceptable; document whether it returns `Some("")` or skip),
  `ret` (map to `pop`/`rip,` or at least `pop` documented), `leave`
- data movement: `mov r64, r64`, `mov r64, imm`, `mov r64, [mem]`, `mov [mem], r64`,
  `mov r32`/`imm` equivalents mapped to 64-bit registers (document width policy)
- arithmetic/logic reg/reg and reg/imm: `add`, `sub`, `and`, `or`, `xor`, `cmp`, `test`, `inc`,
  `dec`, `neg`, `not`
- stack: `push r64/imm`, `pop r64`, `pushfq`/`popfq` if straightforward
- `lea r64, [base + disp]` (address arithmetic only)
- branches: `jmp`/conditional jumps/call/ret may return `.None` (control flow is separate);
  document that `rip` updating is caller's job.
- Memory operands: parse `[reg + imm]`, `[reg - imm]`, `[rip + imm]` (compute absolute address
  `insn.addr + insn.size + imm`), `[reg]`, and `[base + index*scale + disp]` if practical;
  reject unknown forms. Reject operand strings longer than a small cap and unparseable
  immediates (hex `0x...` and decimal).
- Register mapping: x86-64 64-bit registers (`rax`..`r15`, `rsp`, `rbp`) are ESIL registers;
  32-bit names (`eax`..`r15d`) map to their 64-bit name with low-32 semantics documented
  (simplest: treat as same register; tests should assert chosen policy).

## Work items
1. Implement bounded operand parser helpers (`parse_imm`, `split_operands` at top-level comma
   respecting brackets, register normalization, memory parse) with no dynamic recursion.
2. Implement byte load/store expression builders for `[addr]` using `il.blood` byte cells
   (e.g. build a comma-separated ESIL sequence: address, value, `=[addr]`, then shifts/ors to
   assemble 8 bytes; keep expressions under the VM's `MAX_IL_STEPS`/`MAX_IL_TOKEN` limits —
   if an 8-byte load/store needs temp registers, allocate fixed temp names like `__tmp0`
   and document; ensure each token <= 64 bytes).
3. Implement the supported mnemonic handlers listed above; return `.None` for unsupported.
   Ensure expressions are deterministic and do not depend on host state.
4. `lift_x86_64_at` reads up to 15 bytes via `img.read_upto(addr, 15)`, calls
   `decode_x86_64`, then `lift_x86_64`.
5. Tests decode real bytes with `decode_x86_64` (e.g. `48 89 e5` mov rbp,rsp; `b8 2a 00 00 00`
   mov eax,42; `48 83 ec 20` sub rsp,0x20; `48 8b 05 ...` RIP-relative mov; `55`/`5d`
   push/pop rbp; `48 8d 44 24 08` lea rax,[rsp+8]; cmp/test) and pass `lift_x86_64` output to
   `eval_esil` on seeded `IlState`, asserting register/flag/memory results. Include unsupported
   instruction returns `.None` and malformed operands cannot trap.

## Acceptance tests
`packages/engine/x86_lift_tests.blood` covering the lift+eval round trips and edge cases above.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Per-arch lifters beyond x86-64, full x87/SSE/AVX lifting, syscalls, branch/control-flow
modeling, MCP/TUI wiring, integration into `anal.blood`.
