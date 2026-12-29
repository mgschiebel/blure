# WS-2.6 — CFG analysis utilities (dominators, loops, reachability)

## Goal
Add pure, reusable control-flow-graph utilities over the existing `Analysis` basic-block
model: reachability, dominators, post-dominators, natural-loop detection and reverse
postorder, with deterministic ordering and no recursion traps.

## Background / references
- `packages/engine/anal.blood` (`analyze` produces `Analysis { functions: Vec<Function>,
  xrefs }`, `Function { name, addr, size, blocks: Vec<Block> }` where `Block { addr, size }`,
  xrefs have `from`/`to`/`kind` Call/Jump/CondJump/Data), `types.blood` for exact field names.
- `packages/engine/callgraph.blood` for iterative traversal/Kosaraju/SCC style/bounds.
- Standard algorithms: DFS reverse postorder, iterative Cooper-Harvey-Kennedy dominator
  fixed point (or iterative sets with path compression), post-dominators on reversed edges,
  dominator tree + natural loops via back edges (`to` dominates `from`).

## File scope
- NEW `packages/engine/cfg.blood`
- NEW `packages/engine/cfg_tests.blood`
- NEW `docs/workstreams/WS-2.6-cfg-analysis.md` (this brief)

Must not edit `anal.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct FlowBlock {
    pub addr: u64
    pub size: u64
}

@derive(Eq, Show)
pub struct FlowGraph {
    pub entry: u64
    pub blocks: Vec<FlowBlock>
    pub edges: Vec<(u64, u64)>     // deduped (from, to), may include exit/none? only block->block
}

/// Builds one flow graph per function from `Analysis` blocks + Jump/CondJump/full block
/// fallthrough edges (document exact edge derivation + fallthrough rule: block end == next
/// block start unless unconditional jump/call/ret ends block; use xrefs where available).
pub fn build_flow_graphs(img: Image, analysis: Analysis) -> Vec<FlowGraph>

pub fn reachable_blocks(g: FlowGraph, start: u64) -> Vec<u64>  // sorted ascending? document
pub fn reverse_postorder(g: FlowGraph, start: u64) -> Vec<u64>
pub fn dominators(g: FlowGraph) -> Vec<(u64, u64)>   // (block, immediate_dominator), entry self
pub fn post_dominators(g: FlowGraph, exit: u64) -> Vec<(u64, u64)>
pub fn natural_loops(g: FlowGraph) -> Vec<Vec<u64>>  // each loop sorted; loops ordered by header
```
Keep deterministic sorting (addresses ascending for outputs, RPO order for traversal). Handle
functions with 1 block, unreachable/isolated blocks, multiple exits/preds, cycles/self-loops,
edges to unknown addresses (dropped), empty analysis. Use iterative algorithms/no recursion
and explicit caps (blocks/edges bounded by analysis; still guard overflow). Document fallthrough
heuristics precisely in header comment and match tests.

## Work items
1. Derive per-function `FlowGraph` from `Analysis` functions/blocks and xrefs:
   Jump/CondJump xrefs whose `from` is inside a block and `to` maps to a block in same
   function -> edges; CondJump/short block fallthrough to next block when no unconditional
   jump/return ends it (inspect decoded instruction at block end or use heuristic documented;
   keep simple and deterministic); drop cross-function/unknown targets; dedupe edges; blocks
   sorted by addr; entry = first block (min addr) or function.addr if matching block.
2. Implement BFS reachability (bounded visited), iterative DFS reverse postorder.
3. Implement iterative dominators (idom for reachable blocks; entry idom = entry); and
   post-dominators over reversed graph with virtual/selected exit (choose function last block
   or passed exit; document unreachable-to-exit behavior).
4. Natural loops: back edge `u -> h` where h dominates u; collect blocks that reach u without
   passing h (reverse reachability restricted); dedupe/sort; merge multiple backedges per
   header or return one loop per header (document; recommend one per header).
5. Tests build synthetic `Analysis`/FlowGraph cases: chain, diamond, cycle with back edge,
   self-loop, two loops nested/shared header, unreachable block, multiple exits, single block,
   empty graph, unknown edges; assert reachability/RPO/dominators/postdominators/loops exact
   sorted outputs and no traps.

## Acceptance tests
`packages/engine/cfg_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into analysis/MCP/TUI/decompiler, switch-table indirect edges, call graph interprocedural
CFG, loop structure tree/irreducible loop normalization, variable liveness.
