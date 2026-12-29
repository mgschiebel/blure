# WS-2.13 — Deterministic graph layout engine for TUI graph/CFG/call-graph panes

## Goal
Add a pure, bounded graph-layout module for the future TUI graph/call-graph/CFG panes:
given nodes and edges with labels, compute deterministic layered node boxes and edge routes
that fit a viewport; zero TUI/terminal dependencies so it is unit-testable headlessly.

## Background / references
- Planned WS-2.13/2.14 TUI graph/call-graph/CFG pane (currently no graph pane).
- `packages/blure.tui/command.blood` / `app.blood` for package style; `tui.TestApp` tests
  exist but this module is pure data (no tui imports needed) so normal `blood test` works.
- `docs/DECISIONS.md` (native Blood), `docs/BLOOD_NOTES.md` (no `let mut`, bounds).

## File scope
- NEW `packages/blure.tui/graph_layout.blood`
- NEW `packages/blure.tui/graph_layout_tests.blood`
- NEW `docs/workstreams/WS-2.13-graph-layout.md` (this brief)

Must not edit existing TUI files (`app.blood`, `command.blood`, `package.blood`, `main.blood`,
tests), engine/MCP packages, `README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or
`handoff.md`. Integration into actual pane rendering is a later workstream.

## Interfaces
```blood
@derive(Eq, Show)
pub struct LayoutNodeInput {
    pub id: u64
    pub label: str
}

@derive(Copy, Eq, Show)
pub struct LayoutEdgeInput {
    pub from: u64
    pub to: u64
}

@derive(Copy, Eq, Show)
pub struct NodeBox {
    pub id: u64
    pub x: u16               // column, >= 0
    pub y: u16               // row, >= 0
    pub w: u16               // box width in columns
    pub h: u16               // box height in rows (min 1)
}

@derive(Copy, Eq, Show)
pub struct EdgeRoute {
    pub from: u64
    pub to: u64
    pub points: Vec<(u16, u16)>   // polyline points in grid cells (from box edge to box edge)
    pub back_edge: bool           // true when target layer <= source layer
}

@derive(Eq, Show)
pub struct GraphLayout {
    pub nodes: Vec<NodeBox>
    pub edges: Vec<EdgeRoute>
    pub width: u16
    pub height: u16
}

pub fn layout_graph(nodes: Vec<LayoutNodeInput>, edges: Vec<LayoutEdgeInput>, viewport_w: u16, viewport_h: u16) -> GraphLayout
```
Semantics (document in header comment and test):
- Deterministic: same inputs produce byte-identical layout; no randomness/hash iteration
  nondeterminism. Sort/rank nodes deterministically (e.g. Kahn topological layering with
  ties broken by original input order; cycles broken by first unprocessed input node).
- Layered layout top-to-bottom (or left-to-right) with fixed box dimensions computed from label
  length clamped to viewport (e.g. box w = min(max(3, label.len()+2), max(3, viewport_w)) and
  h = 1 or 3; single line label box); nodes placed in layers with spacing, then clamped into
  viewport bounds so x+w <= viewport_w, y+h <= viewport_h when viewport allows (document if
  viewport too small: 0-size layout or clamped; never overflow).
- Edges routed as short polylines between nearest box edges (at least start/end points; add
  intermediate point for back edges/different layers); `back_edge` true for edges to same or
  earlier layer (including cycles/self-loops); drop edges referencing unknown ids; dedupe/
  preserve input order deterministic; caps: max nodes/edges (e.g. 256 nodes/1024 edges) with
  deterministic truncation + `shortcut:` comment; empty inputs -> empty layout of viewport size
  or 0; labels longer than cap truncated.
- All arithmetic u16/u64 overflow-safe; never traps for viewport 0/1/2, empty labels, self
  loops, duplicate ids/edges, huge labels, unknown edge ids.

## Work items
1. Implement deterministic layered ranking + cycle handling and box sizing/placement with
   viewport clamping.
2. Implement edge routing points + back_edge classification, skipping unknown/duplicate edges.
3. Implement caps and bounded label handling.
4. Tests: single node, linear chain, diamond DAG, cycle + self-loop, duplicate ids/edges,
   unknown edge ids, disconnected components, empty graph, tiny viewport (0x0, 1x1, 3x3),
   long labels, determinism check (run twice equal), box bounds within viewport, expected
   layer/order/back_edge flags.

## Acceptance tests
`packages/blure.tui/graph_layout_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Rendering into TUI canvas/panes, mouse/scroll interaction, graph traversal (use callgraph/
analysis), curved/orthogonal beautification, edge labels, animation.
