# WS-2.10 — Pseudo-C function renderer foundation

## Goal
Add a deterministic pseudo-C text renderer for analyzed x86-64 functions: function header, block
labels, lifted C-like statements for common instructions, branch/goto/return statements and
comments for unsupported ones — a bounded decompiler-display foundation built on existing
analysis/decoder/lifters.

## Background / references
- `packages/engine/anal.blood` (`analyze`, `Function { name, addr, size, blocks }`, xrefs),
  `arch.blood` (`decode_x86_64`, `Instruction { addr, size, mnemonic, operands, target }`),
  `x86_lift.blood` (`lift_x86_64`), `stackvars.blood` (`summarize_stack_frames`), `cfg.blood`/
  `dataflow.blood` for CFG info if useful; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/pseudocode.blood`
- NEW `packages/engine/pseudocode_tests.blood`
- NEW `docs/workstreams/WS-2.10-pseudocode.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Renders one x86-64 function to pseudo-C text (deterministic, bounded; never traps).
/// Output starts with `// <name> @ 0x<addr> size=0x<size>\n` and a `<name>(...) {` style
/// header/body; block labels `loc_<hex>:`; statements `x = y;`, `x += y;`, `if (...) goto
/// loc_<hex>;`, `goto loc_<hex>;`, `call 0x<hex>;`, `return;`, memory/stack forms readable;
/// unsupported instructions emitted as `// 0x<addr>: <mnemonic> <operands>` comments.
/// Output length/instruction/block caps with truncation comment; document exact output format.
pub fn render_x86_function(img: Image, analysis: Analysis, func_index: u64) -> Option<str>

/// Renders the function containing `addr` (or `.None` when none); convenience wrapper.
pub fn render_x86_at(img: Image, analysis: Analysis, addr: u64) -> Option<str>

/// Compact function summary used by headers: `sub_401000 @ 0x401000 size=0x20 blocks=3`.
pub fn function_summary(f: Function) -> str
```
Formatting rules (document in header and test exact expected lines):
- Decode instructions in each block (ordered by address, bounded by block size and instruction
  cap); block labels at block addrs (first block may omit label or include `loc_<hex>:`; pick
  one and test).
- Translate common mnemonics with simple operand translation:
  `mov dst, src` -> `dst = src;`; `lea dst, [..]` -> `dst = &[...];`; binary ALU
  `add/sub/and/or/xor` -> `dst += src;` etc; `inc/dec` -> `dst++;`/`dst--;`; `xor reg, reg`
  -> `reg = 0;`; `cmp a, b`/`test a, b` maybe set flags expression comment or `if` condition
  only handled when immediately followed by conditional branch? Simplest: emit `// cmp ...`
  or store last compare text and translate following `jcc` to `if (last_cmp) goto loc_<target>;`
  (document/ test); `jmp target` -> `goto loc_<hex>;`; `call target` -> `call 0x<hex>;` (or
  symbol name if target matches function in analysis? optional documented); `ret` -> `return;`;
  `push/pop` -> maybe `push(...)` / `pop(...)` or comment; unknown -> comment.
- Operand text is Intel/AT&T-ish from decoder (`mov rax, rbx`, `[rbp - 0x8]`); keep it as-is
  in expressions (pseudo-C readability document; optionally convert `[rbp - 0x8]` -> `mem[rbp-8]`).
- Use control-flow targets from decoded `Instruction.target` (or operand hex) to format
  `loc_<hex>` matching block labels so output navigable.
- Caps: max blocks (e.g. 1024), max instructions per block/function, max output bytes (e.g.
  65536) with append truncation marker; malformed/empty/non-x86 returns `.None`/empty
  deterministically; never traps.

## Work items
1. Implement summary + renderer + helper operand/statement translators; exact format docs.
2. `render_x86_at` wrapper: find function by address range/function_at.
3. Tests synthetic x86-64 Image + Analysis (using decoded bytes or manually built Analysis
   with blocks + code) for: simple `mov/add/ret` function, stack `[rbp-8]`, `lea`, `xor eax,
   eax`, conditional jump + cmp if implemented, unconditional jump/loop, call target,
   unsupported instruction comment (e.g. `cpuid`/x87? x87 now supported but lifter maybe none;
   use `cpuid`), multiple blocks/labels, bounds/truncation caps, empty/unknown function index,
   non-x86 arch, malformed bytes; assert exact output lines or key substrings and no traps.

## Acceptance tests
`packages/engine/pseudocode_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Real decompilation (type recovery, expression simplification, control-flow structuring),
multi-arch pseudo-C, MCP/TUI wiring.
