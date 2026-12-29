# WS-2.6 — Graph export formatting (DOT / text summaries)

## Goal
Add pure export helpers that render `CallGraph` and CFG `FlowGraph` structures into readable
Graphviz DOT text and concise summaries, for sharing/visualizing analysis results.

## Background / references
- `packages/engine/callgraph.blood` (`CallGraph { nodes: Vec<CallNode>, edges: Vec<CallEdge> }`,
  `CallNode { addr, name, is_external }`, `CallEdge { from, to }`), `packages/engine/cfg.blood`
  (`FlowGraph { entry, blocks: Vec<FlowBlock>, edges: Vec<(u64,u64)> }`, `FlowBlock { addr,
  size }`), `natural_loops`, `dominators` if useful; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/graph_export.blood`
- NEW `packages/engine/graph_export_tests.blood`
- NEW `docs/workstreams/WS-2.6-graph-export.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Renders a CallGraph as a Graphviz digraph:
/// - header `digraph callgraph {` ... `}`
/// - one node line per node, id `n_<hexaddr>`, label escaped text(name or sub_<hex>),
///   external nodes styled dashed/box or attribute documented
/// - one edge line per edge `n_<from> -> n_<to>;` in graph edge order
/// - escape quotes/backslashes/newlines/control chars in labels; cap nodes/edges/label len
///   with documented deterministic truncation; empty graph -> valid empty digraph.
pub fn callgraph_to_dot(g: CallGraph) -> str

/// Renders one CFG as a DOT digraph: node per block label `0x<addr>\\n<size>B`,
/// entry node highlighted/attribute, edges in order; label escaping/caps same.
pub fn flowgraph_to_dot(g: FlowGraph) -> str

/// Concise text summary: `callgraph: <N> nodes, <E> edges, <X> external` or
/// `cfg: <B> blocks, <E> edges, entry=0x<hex>`.
pub fn callgraph_summary(g: CallGraph) -> str
pub fn flowgraph_summary(g: FlowGraph) -> str
```
All output bounded (e.g. max 65536 chars; cap nodes/edges, `shortcut:` comment), deterministic,
no traps on empty/duplicate/weird names; escape helper handles `"` `\` `\n` `\r` `\t` and
control <0x20/0x7f as `\\xNN` or similar documented. Tests assert exact DOT strings for small
graphs, escaping, empty graph, duplicate edges/nodes behavior (preserve input order or dedupe?
document; recommend preserve edges order, skip edge referencing unknown node? document/test),
caps/truncation, summaries.

## Work items
1. Implement escaping/label/bounds helper(s).
2. Implement DOT renderers and summaries per interface; deterministic/capped.
3. Tests: manual CallGraph/FlowGraph structs (empty, single, chain, cycle, external nodes,
   weird names with quotes/newlines/unicode/control, duplicate edges, unknown edge endpoints,
   caps); exact expected strings or key substrings + deterministic rerun; assert no traps.

## Acceptance tests
`packages/engine/graph_export_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Writing files, DOT parsing/round-trip, layout coordinates, MCP/TUI wiring.
