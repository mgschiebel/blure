# WS-2.15 — TUI Graph pane CFG mode

## Goal
Extend the TUI Graph pane with a CFG view for the function containing the current seek:
add a `:graph` command (or `:graph cfg`/`:graph call`) to switch the Graph pane between the
existing call graph and the current function's control-flow graph, rendered via
`engine.build_flow_graphs` + `graph_layout`/`engine.flowgraph_to_dot`-like node/edge data;
keep existing call graph behavior and tests passing.

## Background / references
- `packages/engine/cfg.blood` (`build_flow_graphs`, `FlowGraph { entry, blocks, edges }`),
  `packages/engine/graph_export.blood` (`flowgraph_to_dot`, `flowgraph_summary`,
  `callgraph_to_dot`), `callgraph.blood`, `anal.blood`.
- `packages/blure.tui/app.blood` (Graph pane implementation from WS-2.13: builds call graph
  nodes/edges for layout, draws boxes/edges, selection/Enter; refresh on seek; remote behavior;
  `pane_lines`/selection; `graph_layout.blood`), `command.blood`, `app_tests.blood`.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-graph-cfg.md` (this brief)

Must not edit engine/MCP/protocol/other TUI files, README/docs/handoff. Do not weaken tests.

## Behavior
- Add UiState field e.g. `graph_mode: GraphMode` (enum `Call`/`Cfg` default `.Call`) and maybe
  cached node/edge data; console command `graph [call|cfg]` (aliases optional) parses args
  (empty -> call graph? or cfg? define: `:graph` with no arg cycles Call->Cfg or switches to
  Cfg; document and test; simplest `:graph cfg` and `:graph call` plus `:graph` toggles).
  Command `pane graph` stays call/cfg current mode. Update `:help`.
- Build CFG view for local image: find function containing `s.seek` (analysis = engine.analyze
  already computed in refresh; use `engine.build_flow_graphs` or inspect `build_flow_graphs`
  signature takes img/analysis; select graph whose blocks contain seek or function starts;
  fallback error/empty "no function at 0x..."). Layout nodes = blocks with labels e.g.
  `0xADDR` (and maybe `entry` marker), edges = flowgraph edges; pass to `layout_graph` and
  render using existing Graph pane drawing; node id mapping block addr; Enter jumps to block
  address (seek + Disassembly or keeps Graph? match current Graph Enter behavior documented;
  existing Graph Enter jumps to selected node's function/address and switches to Disassembly;
  for CFG select block addr). Keep call graph mode unchanged.
- Remote mode: no local image; CFG mode shows notice/empty (same limitation as call graph);
  document.
- Tests: parse_command `graph cfg`/`graph call`/`graph` invalid args; local `/bin/ls` load,
  select Graph pane, switch CFG mode -> `[Graph]` pane draws block nodes (labels with hex) and
  edges, Enter jumps to selected block address (or documented behavior); switch back call
  mode still shows functions; no function at seek (unmapped seek) graceful; existing graph
  pane/compact layout tests pass; PTY script.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Per-block disassembly labels, edge labels, remote protocol additions, graph pan/zoom.
