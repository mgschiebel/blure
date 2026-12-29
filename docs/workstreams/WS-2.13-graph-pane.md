# WS-2.13 — TUI Call-graph pane backed by graph_layout

## Goal
Wire the deterministic graph layout module (`packages/blure.tui/graph_layout.blood`) into a
real TUI pane: a `Graph` pane displaying the call graph of the open binary (nodes = functions,
edges = call xrefs) laid out with `layout_graph`, selectable/jumpable via Enter, with key
`0`, `:pane graph`, and within viewport resizing.

## Background / references
- `packages/blure.tui/graph_layout.blood` (`LayoutNodeInput`, `LayoutEdgeInput`, `NodeBox`,
  `EdgeRoute`, `GraphLayout`, `layout_graph` currently package-private after lint fix; make
  it `pub` again now that production code calls it, and update graph_layout_tests to call it
  qualified or keep unqualified as works).
- `packages/blure.tui/app.blood` (UiState panes enum, draw layout, handle_key 1-9, command
  execution, refresh_local_views/start_remote sync; `snapshot.functions` has
  `FunctionInfo { name, addr, size, blocks }`; xrefs cached in `s.xrefs` only for seek;
  full call graph edges can be computed locally via engine `build_call_graph(analyze(img))`
  in local mode or from cached function snapshot? Document source; remote mode can derive
  edges only if available—show nodes without edges when unavailable or add protocol DTO; keep
  remote minimal documented).
- `packages/blure.tui/command.blood` (`Pane` enum, `parse_pane_name`, `parse_command`).
- `packages/blure.tui/app_tests.blood` (headless `tui.TestApp` patterns, pane_len/query tests).

## File scope
- `packages/blure.tui/graph_layout.blood` (make layout_graph pub + any small fixes)
- `packages/blure.tui/graph_layout_tests.blood` (update if needed)
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.13-graph-pane.md` (this brief)

Must not edit engine/MCP packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Add `Graph` variant to TUI `Pane` enum (append after Types to preserve existing pane
  indices/tests; key `0` selects Graph; `Tab` cycling includes Graph last/first according to
  existing cycle behavior; compact tab label e.g. `"Gph"` or `"G"` within 60-column test width;
  command `pane graph` / `p graph` / `g` alias via `parse_pane_name`; `:graph` command alias or
  `pane graph` only—document).
- Build graph nodes from current functions (snapshot.functions or local image analysis):
  `LayoutNodeInput { id: addr, label: name or sub_<hex> }`; edges from call xrefs between
  functions (local: `engine.analyze`+xrefs or `engine.build_call_graph`; remote: if no edge
  data available in snapshot, derive empty edges or use existing cached xrefs? document
  limitation). Cap nodes/edges to layout caps (e.g. first 64 nodes) deterministically.
- Draw Graph pane: title `[Graph]` in pane header/tab; render node boxes and edges as ASCII in
  the content pane using `layout_graph` coordinates scaled/offset to content viewport, clipping
  to viewport bounds; draw node label at x,y and edges with simple line/arrow chars; selected
  node highlighted (e.g. reverse style or `>` marker) and j/k or arrow keys move selection in
  node-address order; Enter jumps/seeks to selected node address (switches to Disassembly or
  keeps Graph? existing enter_selected behavior seeks + opens Disassembly for functions; match
  that). Mouse clicks on graph nodes optionally not required.
- Recompute layout on resize/refresh; no crash if empty graph/no functions/remote without
  edges; `pane_len`/draw helpers handle Graph without breaking existing panes.
- Tests in app_tests.blood: `parse_command("pane graph")`/`p graph`, key `0` selects Graph,
  local `/bin/ls` Graph pane draws `[Graph]` and at least one function label/box, Enter jumps
  to selected node address (or documents Graph selection behavior), empty state draws cleanly,
  existing pane tests still pass; graph_layout tests still pass; lint 0 (layout_graph now
  wired/public).

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries (and PTY script if TUI draw
changes could affect layout; run `python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`).

## Out of scope
Pan/zoom/mouse edge interaction, edge labels, remote protocol changes for edges, CFG per-block
graph, graph themes, annotation graph.
