# WS-2.15 — TUI graph DOT export commands

## Goal
Expose the engine graph export helpers in the TUI console: `:exportdot <path>` writes the
current binary's call graph as Graphviz DOT (computed from analysis/callgraph), and
`:exportcfg <addr> <path>` writes the CFG DOT for the function containing `<addr>` (via
`cfg.build_flow_graphs` + `graph_export.flowgraph_to_dot`); status reports bytes written or a
clear error; paths validated/bounded.

## Background / references
- `packages/engine/graph_export.blood` (`callgraph_to_dot`, `flowgraph_to_dot`,
  `callgraph_summary`, `flowgraph_summary`), `callgraph.blood` (`build_call_graph`),
  `cfg.blood` (`build_flow_graphs`, `FlowGraph`), `anal.blood` (`analyze`).
- `packages/blure.tui/app.blood` (UiState `image`, console execute_command already
  `needs { std.sys.Fs }`, `path`, `seek`; save/load project/config command patterns),
  `command.blood`, `app_tests.blood`.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-graph-export.md` (this brief)

Must not edit engine/MCP/protocol packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Commands:
  - `exportdot <path>` (alias `export-graph <path>` optional): requires local image loaded
    (`s.image` Some; error status "no binary loaded" otherwise; remote mode error "export is
    available in local mode only" like load guard); compute analysis = engine.analyze(img) +
    graph = engine.build_call_graph(analysis); text = engine.callgraph_to_dot(graph); write via
    std.sys.Fs.write(path, std.bytes.of_str(text)); status `exported call graph (<N> bytes) to
    <path>` or `cannot export graph: <kind message>`; validate path non-empty and length <=
    4096; empty arg -> Invalid.
  - `exportcfg <addr> <path>`: parse first arg via `parse_addr`; second non-empty path; compute
    analysis/functions or graphs = engine.build_flow_graphs(img, analysis); choose graph whose
    function contains addr (match analysis.functions[i].addr <= addr < addr+size or block
    addr == addr; document; if none error "no function at 0x..."); write
    engine.flowgraph_to_dot(graph); status with bytes/addr/path; invalid args -> Invalid.
  Update `:help`; parse_command tests.
- Tests: parse_command for both (valid/invalid/missing args/non-numeric addr); local /bin/ls
  console `exportdot /tmp/opencode/blure-callgraph.dot` creates file containing `digraph
  callgraph {` and status contains exported; `exportcfg` with entry/seek address (state.seek
  after load) writes `digraph` and status; nonexistent/unwritable path returns error status
  (use `/nonexistent-dir/x.dot`); empty state errors cleanly; existing tests/PTY pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
DOT layout/preview rendering, exporting annotations/types, remote RPC export, file chooser.
