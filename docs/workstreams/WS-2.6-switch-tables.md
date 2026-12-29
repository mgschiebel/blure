# WS-2.6 — Switch/jump-table detection utilities

## Goal
Add a bounded switch/jump-table detection module over analyzed x86-64 (and common AArch64/ARM
where practical) function ranges, recovering table addresses, entry counts and target lists for
indirect control-flow recovery.

## Background / references
- `packages/engine/anal.blood` (`analyze`, `Analysis { functions, xrefs }`, basic blocks);
  `packages/engine/arch.blood` (`Instruction`, `decode_x86_64`, x86 operand text style);
  `packages/engine/resolve.blood` for scanning analyzed blocks and resolving RIP-relative data.
- Common idioms: x86-64 `jmp [rax*8 + table]` / `jmp [rip + disp]` preceded by bounds-check
  `cmp reg, N`/`ja default`; PIC tables of 32-bit relative offsets (`.rodata`) or 64-bit
  absolute/relative pointers; AArch64 `br xN` preceded by `adr`/`adrp`+`add` table base and
  `ldr x, [base, x, lsl #3]` if straightforward.
- `docs/DECISIONS.md` (untrusted input), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/switch.blood`
- NEW `packages/engine/switch_tests.blood`
- NEW `docs/workstreams/WS-2.6-switch-tables.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct SwitchTable {
    pub insn_addr: u64       // address of the indirect branch/table dispatch instruction
    pub table_addr: u64      // start address of the table in the image
    pub entry_size: u64      // 4 or 8 bytes
    pub count: u64           // recovered number of entries
    pub targets: Vec<u64>    // resolved target addresses (bounded, deduplicated in order)
}

/// Finds switch tables in analyzed function ranges of `img`.
/// Returns partial/empty results on unsupported arch/malformed bytes and never traps.
pub fn find_switch_tables(img: Image, analysis: Analysis) -> Vec<SwitchTable>
```
Also expose pure helpers if useful (document in header):
- `read_table_entries(img, table_addr, entry_size, count, base)` → resolved absolute targets
  with bounds checks and caps (`shortcut:` max entries e.g. 256).
- Detection must rely only on decoded instruction text (`Instruction.mnemonic`/`operands`
  format from `arch.blood`) and `img` section reads; no host services or FFI.

## Work items
1. Scan each function's blocks/ranges with the existing arch disassembler (`engine.disassemble`
   or `decode_x86_64` loop), bounded by block/function size and a max instruction cap.
2. x86-64: detect indirect jump forms (`jmp reg`, `jmp [base + index*scale + disp]`,
   `jmp [rip + disp]`) and recover table base/count using nearby `cmp reg, imm`/`mov reg, imm`
   bounds and table contents: validate entry targets map into executable sections, support
   4-byte table of image-base-relative/absolute values and 8-byte absolute pointers; heuristic
   count from preceding compare immediate plus one when available, otherwise grow until an
   invalid/out-of-section entry with a hard cap. Document exact heuristics and limits.
3. AArch64/ARM (best-effort, clearly documented): recognize `br` table dispatch with adjacent
   `adr`/`adrp`+`add` base and load; if not practical, return nothing for those arches rather
   than false positives.
4. Bounds/caps: max scanned instructions per function, max entries per table, reject addresses
   outside sections/file data, prevent integer overflow in address+offset/entry*count math.
   Never trap on malformed/truncated bytes, non-executable/missing sections, huge compares or
   non-x86 formats.
5. Tests: build synthetic `Image` + `Analysis` with x86-64 bytes exercising a 4-byte relative
   table and an 8-byte absolute pointer table (hand-encoded instruction streams, e.g.
   `cmp eax, 2; ja ...; jmp [rip+disp]`/table bytes), assert `SwitchTable` addr/table/count/
   targets; include caps/false-positive prevention, empty image/analysis, and malformed bytes.

## Acceptance tests
`packages/engine/switch_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into `anal.blood`/analysis xrefs/MCP/TUI, decompiler/disassembly CFG changes, full
compiler-specific switch idiom table, non-x86 exhaustive detection.
