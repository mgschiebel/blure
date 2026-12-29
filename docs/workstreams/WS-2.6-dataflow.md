# WS-2.6 — Register def/use and basic-block liveness analysis

## Goal
Add pure x86-64 register def/use and liveness analysis over basic blocks from `Analysis` and
decoded instruction text, foundational for decompiler/variable recovery.

## Background / references
- `packages/engine/anal.blood` (`Analysis`, `Function`, `Block`, xrefs), `arch.blood`
  (`decode_x86_64`, `Instruction { mnemonic, operands }`, register names 64/32/16/8-bit,
  memory operands, implicit `rsp`/`rip`/flags effects).
- `packages/engine/stackvars.blood`, `cfg.blood` (wave 8 new cfg utilities; read if present)
  for style and flow graph building; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dataflow.blood`
- NEW `packages/engine/dataflow_tests.blood`
- NEW `docs/workstreams/WS-2.6-dataflow.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct BlockRegInfo {
    pub block_addr: u64
    pub uses: Vec<str>       // sorted unique input registers read before written
    pub defs: Vec<str>       // sorted unique registers written
    pub live_in: Vec<str>    // sorted unique live-in registers (after liveness fixpoint)
    pub live_out: Vec<str>   // sorted unique live-out registers
    pub uses_memory: bool
    pub has_call: bool
    pub has_ret: bool
}

@derive(Eq, Show)
pub struct FunctionDataflow {
    pub func_addr: u64
    pub func_name: str
    pub blocks: Vec<BlockRegInfo>   // same order as function.blocks
}

/// Computes per-block def/use, flags effects and backward liveness over each function's
/// block control-flow graph (fallthrough + Jump/CondJump xrefs, x86-64 only; empty otherwise).
pub fn analyze_dataflow(img: Image, analysis: Analysis) -> Vec<FunctionDataflow>

/// Returns canonical 64-bit register name for x86-64 subregister operand (e.g. "eax" ->
/// "rax", "al" -> "rax") or `.None` for non-register/implicit strings.
pub fn canonical_x86_reg(name: str) -> Option<str>
```
Rules (document in header and test):
- Canonicalize all x86-64 general registers (64/32/16/8-bit incl. `r8d`..`r15b`, `sil`/
  `dil`/`spl`/`bpl`, `al`..`bh`) to 64-bit names so liveness is register-level; ignore `rip`
  in defs/uses; `rsp`/`rbp` can be included unless documented excluded (recommend include
  only when explicitly operand; document).
- Instruction operand semantics for common subset: parse `mnemonic` + operand list from
  `Instruction.operands` (top-level comma split respecting brackets); determine destination
  vs sources per mnemonic:
  - `mov`/`movzx`/`movsx`/`lea`: dst def, src use (lea memory address registers/rip used;
    destination def)
  - binary ALU `add/sub/and/or/xor/imul/shl/shr/sar/rol/ror`: dst both use+def (unless dst is
    immediate? immediate not register), src use
  - `inc/dec/neg/not`: dst use+def
  - `cmp/test`: both use; `push`: src use (+ implicit rsp if documented); `pop`: dst def
  - `call`: uses and defs any regs mentioned + has_call true (calls clobber caller-saved
    registers? Document whether liveness treats calls as barriers/clobbers; simplest: mark
    has_call and do not synth clobbers, document)
  - `ret`: has_ret true; `jmp/jcc`: operand memory/register uses, no def
  - unknown mnemonic: collect all register operands as uses conservatively (document) and
    memory flag if `[` present.
- uses of a block = registers read before written within the block (instructions ordered by
  address); defs = all written; memory/call/ret flags from instructions. If no `x86_64` arch
  return empty.
- Liveness fixpoint per function: successors = fallthrough to next block when the block does
  not end with unconditional `jmp`/`ret` (or terminal) + Jump/CondJump xref targets mapping
  to blocks in same function; equations `live_out = union live_in(succ)`, `live_in = uses ∪
  (live_out − defs)`; iterate bounded (max blocks*16 iterations or worklist) until stable;
  deterministic sorted vectors. Calls clobber? Document chosen convention (e.g. calls do not
  add implicit clobbers; or include SysV caller-saved on call? Simpler: no synthetic clobbers,
  document; tests align).
- Handle missing blocks/empty analysis/non-x86/malformed instruction text/unparseable
  operands gracefully; caps to avoid traps.

## Work items
1. Implement `canonical_x86_reg` mapping table/rules for all GPR aliases.
2. Implement bounded operand/mnemonic parser and per-instruction use/def classification;
   iterate function blocks/ranges via `img.read_upto` + `decode_x86_64`, bounded by block size
   and instruction cap (e.g. 4096/block, `shortcut:`).
3. Build per-function CFG edges (fallthrough + Jump/CondJump xrefs) and run iterative
   liveness fixpoint; sort/dedupe register lists.
4. Tests synthesize x86-64 Image + Analysis: straight-line block defs/uses; use-before-def;
   `mov`/`add`/`cmp`/`push`/`pop`/`call`/`ret`/`lea`; fallthrough liveness across blocks;
   conditional jump diamond; loop fixpoint (live-in propagates); unknown mnemonic
   conservative; subregister canonicalization; non-x86 empty; malformed/short bytes; assert
   bare lists/live_in/live_out/flags exact.

## Acceptance tests
`packages/engine/dataflow_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Interprocedural analysis, flags/vector/FP registers, memory alias/reaching definitions,
decompiler integration, MCP/TUI wiring.
