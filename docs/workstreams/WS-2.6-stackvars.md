# WS-2.6 — x86-64 stack frame / local variable access summary

## Goal
Recover basic stack frame layout and local variable accesses from analyzed x86-64 functions:
frame size, `[rbp - off]` / `[rsp + off]` slots, and read/write/access counts/sizes.

## Background / references
- `packages/engine/arch.blood` (`decode_x86_64`, instruction operand text e.g.
  `mov [rbp - 0x8], rax`, `lea rax, [rbp - 0x10]`, `sub rsp, 0x20`, `push rbp`),
  `packages/engine/anal.blood` (`Analysis`, functions/blocks; `analyze` disassembles blocks).
  `packages/engine/stackvars` will be new.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/stackvars.blood`
- NEW `packages/engine/stackvars_tests.blood`
- NEW `docs/workstreams/WS-2.6-stackvars.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct StackVar {
    pub offset: i64        // negative rbp-relative offset (e.g. -8), or positive rsp-relative
    pub size: u64          // access width in bytes (1/2/4/8; max seen if mixed)
    pub reads: u64
    pub writes: u64
}

@derive(Eq, Show)
pub struct StackFrame {
    pub func_addr: u64
    pub func_name: str
    pub frame_size: u64    // 0 when unknown; derived from prologue `sub rsp, imm`/pushes
    pub uses_frame_pointer: bool
    pub vars: Vec<StackVar>
}

/// Summarizes stack frames for functions in `analysis` (x86-64 only; empty otherwise).
/// Reads instructions from `img` per block/range, bounded and never trapping.
pub fn summarize_stack_frames(img: Image, analysis: Analysis) -> Vec<StackFrame>
```
Variable slot key: rbp-relative negative offsets normalized to `[rbp - off]` (offset = -off
<= -1); rsp-relative positive offsets normalized as positive `+off`; document in header how
mixed rbp/rsp functions are handled (prefer rbp when frame pointer used; ignore `[rsp]` call
scratch beyond cap or record). Only track accesses within frame bounds when frame known? Keep
simple: record any parsed stack memory operand, cap vars per function (e.g. 256, `shortcut:`
comment), max instructions/function, max functions.

## Work items
1. For each function (x86-64) iterate blocks (or addr..addr+size if no blocks) with
   `img.read_upto(...,15)` + `decode_x86_64`; bounded by function size and instruction cap.
2. Detect prologue/epilogue: `push rbp` => uses_frame_pointer true; `mov rbp, rsp`; track
   `sub rsp, imm`/`add rsp, imm` for frame_size; `push rbp` counts 8; stop/reset logic simple
   and documented. Compute frame_size if `sub rsp, imm` found (max/initial offset + pushes).
3. Parse memory operands of instruction operands for `[rbp - 0xN]`, `[rbp + 0xN]`,
   `[rsp + 0xN]`, `[rsp - 0xN]` forms from arch operand text; determine access width from
   mnemonic/operand size hints if available (`byte`/`word`/`dword`/`qword` prefix or register
   suffix e.g. `eax`=4, `rax`=8, `al`=1); classify destination vs source operand position for
   write vs read: `mov [mem], reg` writes; `mov reg, [mem]`/`cmp`/`test`/`add`/`sub` etc
   reads (with destination memory write + read for read-modify-write ops; document rule).
   Count accesses; merge same offset updating max size.
4. Ignore non-stack operands/RIP-relative/unparseable; never trap on malformed bytes/strings;
   empty/non-x86 images return empty.
5. Tests synthesize x86-64 Image + Analysis with hand-encoded instruction bytes:
   prologue `push rbp; mov rbp, rsp; sub rsp, 0x20`; `mov [rbp - 8], rax`;
   `mov dword [rbp - 0x10], 5`; `mov rax, [rbp - 8]`; `lea rax, [rbp - 0x18]` (should it count?
   document/test chosen rule); `add [rbp - 8], eax` RMW; multiple accesses same slot;
   epilogue; functions without frame pointer (`sub rsp, 0x10` + rsp-relative); non-x86 empty;
   malformed/truncated bytes; assert frame_size/uses_frame_pointer/offsets/sizes/reads/writes.

## Acceptance tests
`packages/engine/stackvars_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `anal.blood`/`variables`/decompiler/MCP/TUI, non-x86 stack frames, type inference,
register liveness, branch-sensitive variable lifetime.
