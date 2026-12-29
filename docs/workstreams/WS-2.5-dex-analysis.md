# WS-2.5 — Dalvik/DEX analysis integration (functions + basic blocks)

## Goal
Extend generic analysis (`engine.analyze`) to handle Dalvik/DEX images: use loader code
symbols/sections to produce functions with Dalvik instructions as blocks (and call xrefs if
straightforward from invoke opcodes), instead of returning empty functions for `.Dalvik`.

## Background / references
- `packages/engine/anal.blood` (`analyze(img) -> Analysis`, architecture dispatch by `img.info.arch`;
  read full file to understand function/block/xref construction for other arches).
- `packages/engine/dalvik.blood` (`decode_dalvik`/`disassemble_dalvik`, operand formatting),
  `dex.blood` loader (code sections/symbols/entry mapping; verify `img.read_upto` works for
  code addresses), `arch.blood` dispatch (`disassemble` now supports .Dalvik), `dex_tests.blood`
  and `dispatch_tests.blood` for synthetic loaded DEX fixture style; `docs/BLOOD_NOTES.md`.
- Existing analysis output types `Analysis { functions: Vec<Function>, xrefs: Vec<Xref> }`,
  `Function { name, addr, size, blocks: Vec<Block> }`, `Block { addr, size }`, `Xref { from,
  to, kind }`, `XrefKind` variants.
- For Dalvik: branch targets are code-unit relative (decode returns target for goto/if/switch?
  check dalvik.blood), calls via `invoke-*` operands are method indices not addresses (unless
  symbols resolve? loader symbols names maybe methods but no address mapping to invoked method
  index; keep call xrefs empty or only resolve direct targets if operand has address? Document
  limitation: no invoke xrefs without method index->address map).
- Implementation approach: for `.Dalvik` images, iterate `img.symbols` with kind .Func defined
  (non-import) and addr>0 as function starts; cap functions; for each function, decode
  instructions in its address range/size via `img.read_upto`/decode_dalvik bounded unit count;
  split blocks at decoded branch targets (`target` Some) and after branch/return/throw/
  switch? (document; simple linear blocks split at branch targets and after unconditional
  control transfer/return maybe); block sizes in bytes match instructions; sort blocks by addr;
  xrefs from branch instructions (target Some) with kind Jump/CondJump (based on mnemonic
  `goto`/`if-`/`switch`? `goto` Jump, conditional/switch CondJump; document); dedupe/sort
  xrefs; cap counts like other arch analysis. If no code symbols, fallback to entry
  region/section? Document; perhaps empty functions if no symbols. Keep existing behavior for
  all other architectures unchanged.

## File scope
- `packages/engine/anal.blood`
- NEW `packages/engine/dex_anal_tests.blood`
- `docs/workstreams/WS-2.5-dex-analysis.md` (this brief)

Must not edit `dex.blood`/`dalvik.blood`/other engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces
No public API changes; `engine.analyze(img)` now returns Dalvik functions/blocks/xrefs for
`.Dalvik` images.

## Work items
1. Read `anal.blood` dispatch and add `.Dalvik` branch using a new private Dalvik analysis
   helper; preserve all existing arch behavior/caps.
2. Build functions from defined function symbols (name, addr, size) from DEX loader symbols;
   if multiple symbols same addr dedupe deterministically (sorted by addr/name); cap functions.
3. Decode instructions within each function range, bounded; build basic blocks splitting at
   branch targets and after terminating instructions (`return*`, `throw`, `goto*`; document);
   block sizes bytes; ensure instruction decode failures don't loop/trap (stop block/function).
4. Collect branch xrefs with targets (goto -> Jump, if-*/switch -> CondJump or as decode target
   implies; `Instruction` has no kind; infer from mnemonic prefixes documented) + dedupe/sort;
   maybe resolve invoke calls to `img.symbols` method names? Skip invoke xrefs with doc.
5. Tests (new `dex_anal_tests.blood`): synthetic Dalvik Image (or minimal DEX from existing
   tests) with mapped code section + function symbols; verify functions names/addr/size,
   blocks covering instructions and split at branch target/return, xrefs from goto/if,
   malformed/truncated bytes stop safely, no symbols/empty code -> empty functions, non-Dalvik
   existing analyze tests unchanged.

## Acceptance tests
`packages/engine/dex_anal_tests.blood` + full `blood test` pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Method index->address invoke resolution, switch payload/table decoding, try/catch exception
edges, DEX debug/line info in analysis, MCP/TUI changes.
