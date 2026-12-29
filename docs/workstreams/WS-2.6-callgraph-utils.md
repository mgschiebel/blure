# WS-2.6 — Call-graph analysis utilities

## Goal
Provide pure, reusable call-graph utilities over the existing `Analysis` model: build a node/edge
graph from analyzed functions and `Call` xrefs, and answer caller/callee, reachability and cycle
questions. Frontends (MCP `call_graph`, the future TUI graph pane, protocol DTOs) can share this
instead of each rebuilding edges inline.

## Background / references
- `packages/engine/anal.blood` — `analyze` produces `Analysis { functions, xrefs }` with
  `XrefKind.Call` for direct call targets; each call target is also queued as a function.
- `packages/engine/types.blood` — `Function { name, addr, size, blocks }`, `Xref { from, to, kind }`.
- `packages/blure.mcp/tools_analysis.blood` — current `call_graph` tool builds `(from, to)` edges
  inline with a linear `Analysis.function_at` lookup and a `Vec.contains` dedupe.
- Upstream reference: rizin `rz_analysis_graph_t` / call-graph traversal helpers; Cutter
  `GraphWidget`/`CallGraph`.

## File scope
- NEW `packages/engine/callgraph.blood`
- NEW `packages/engine/callgraph_tests.blood`
- NEW `docs/workstreams/WS-2.6-callgraph-utils.md` (this brief)

Does not edit shared files (`types.blood`, `anal.blood`, MCP/TUI, docs status, `handoff.md`).
Integration (MCP/TUI wiring, protocol DTOs) is left to the integrator.

## Interfaces
```blood
@derive(Eq, Show)
pub struct CallNode {
    pub addr: u64
    pub name: str
    pub is_external: bool   // call target that is not a known function
}

@derive(Copy, Eq, Show)
pub struct CallEdge { pub from: u64, pub to: u64 }

pub struct CallGraph { pub nodes: Vec<CallNode>, pub edges: Vec<CallEdge> }

pub fn build_call_graph(a: Analysis) -> CallGraph
pub fn callers(g: CallGraph, addr: u64) -> Vec<u64>
pub fn callees(g: CallGraph, addr: u64) -> Vec<u64>
pub fn reachable_from(g: CallGraph, start: u64) -> Vec<u64>
pub fn strongly_connected_cycles(g: CallGraph) -> Vec<Vec<u64>>
```

Contract:
- `build_call_graph`: nodes from `Analysis.functions` (one per address, duplicates dropped) plus
  one external node for every `Call` target that is not a known function (named `sub_<hex>`,
  `is_external = true`). A `Call` xref is attributed to the function whose address range
  (`addr <= from < addr + size`) or start address contains the call instruction; xrefs outside
  any function are dropped. Edges are deduplicated by `(from, to)`. Nodes are sorted by `addr`
  and edges by `(from, to)`.
- `callers`/`callees`: addresses on the other end of matching edges, sorted and deduplicated.
- `reachable_from`: all node addresses reachable through call edges, sorted; includes `start`
  when it is a node and returns empty otherwise. A visited set bounds the walk, so cycles end.
- `strongly_connected_cycles`: Kosaraju SCCs that are actual cycles (size > 1, or a singleton
  with a self-loop); members sorted ascending, components ordered by smallest address. Acyclic
  graphs return empty. Implemented with explicit stacks (no recursion), so deep graphs cannot
  overflow the Blood stack.

Complexity: attributed source lookup is a binary search over functions sorted by address
(`O(log F)` for the normal non-overlapping case) instead of a scan per xref; edge dedupe is
`O(E log E)`. Traversals are `O(N + E)`. No explicit size caps are added; `analyze` already caps
functions and xrefs.

## Work items
1. Build nodes from functions with duplicate-address suppression; keep the first name.
2. Attribute each `Call` xref to its containing function via binary search over starts, with a
   bounded backward scan for overlapping ranges (`shortcut:` comment documents the 64-start cap).
3. Add external nodes for unknown call targets and dedupe edges by `(from, to)` after sorting.
4. Implement `callers`/`callees` with a `Set` for dedupe and sort the result.
5. Implement `reachable_from` as a FIFO BFS with a visited set (queue index, no `pop`).
6. Implement `strongly_connected_cycles` as two-pass iterative Kosaraju over forward and reverse
   adjacency maps; omit acyclic singletons; sort members and components.
7. Handle empty graphs, unknown source/target addresses, duplicate functions/xrefs, self-loops
   and cycles without trapping.

## Acceptance tests
`packages/engine/callgraph_tests.blood` (synthetic `Analysis` structs, no Image needed):
- empty analysis → empty nodes/edges and empty query results;
- chain a→b→c: node/edge contents, `callees(a)`, `callers(b)`, empty caller/callee answers;
- nodes sorted by address and a call inside a function range attributed to its start;
- diamond a→{b,c}→d: four edges, two sorted callees of `a`, two sorted callers of `d`;
- repeated call xrefs (identical and from another address in the same function) collapse to one
  edge; `Jump`/`CondJump`/`Data` xrefs are ignored;
- call to an address that is not a function → external node (`is_external`, `sub_4000` name),
  reachable, no callees;
- call from an address outside every function is dropped;
- self-loop: one edge, callees include itself, reachability terminates, SCC `[[addr]]`;
- cycle a→b→c→a with a d→c tail and an e→e self-loop: SCCs `[[a,b,c], [e]]`, reachability from
  `a` covers the cycle once, from `d` reaches the cycle, from an unknown address is empty;
- two independent cycles → components sorted by smallest address.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui
```

## Out of scope
- MCP `call_graph` / protocol DTO / TUI graph-pane wiring (integrator follow-up; the existing MCP
  tool keeps its inline edge builder until then).
- Fusing resolved indirect calls (`resolve.blood`, `ResolvedCall.target`) into graph edges.
- Resolving call targets to the containing function when the target is an interior address
  (only exact function addresses are "known"); call targets stay external nodes.
- Cross-function `Jump`/`CondJump` edges, recursion depth annotations, caller/callee counts,
  DOT/JSON rendering, reverse-graph caching across calls (each query rebuilds adjacency).
