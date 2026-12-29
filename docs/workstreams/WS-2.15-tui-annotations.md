# WS-2.15 — TUI annotations pane and console commands

## Goal
Surface the engine annotations model in the TUI: an Annotations pane listing comments/flags/
bookmarks with Enter-to-seek, plus console commands to add/remove comments, flags and bookmarks
for the current binary; persisted via existing project v3 save/load.

## Background / references
- `packages/engine/annotations.blood` (`Annotations { comments, flags, bookmarks }`,
  `add_comment`, `remove_comment`, `set_flag`, `remove_flag`, `add_bookmark`,
  `remove_bookmark`, `sorted_*`, `comment_at`, `flags_at`, `bookmark_at`).
- `packages/blure.tui/app.blood` (`UiState`, panes enum now includes Graph after wave 9;
  `types: Vec<TypeDef>` already persisted in project v3; console save/load; draw tabs/panes;
  selection/enter behavior; `refresh_local_views`/snapshot).
- `packages/blure.tui/command.blood` (`Command` enum + `parse_command`; existing commands
  seek/pane/search/type/save/load/entry/help/quit).
- `packages/protocol/protocol.blood` `ProjectFileV3` includes comments/flags/bookmarks; TUI
  currently writes empty annotations and ignores loaded annotations—wire them into UiState.
- `packages/blure.tui/app_tests.blood`, `packages/blure.tui/graph_layout_tests.blood` (ensure
  no pane-index/layout regressions at 60 cols; compact tab labels).

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-annotations.md` (this brief)

Must not edit engine/MCP/protocol packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Add `pub annotations: engine.Annotations` to `UiState` (default `engine.Annotations.new()`
  in all initializers/tests/load_state/start_remote; preserve existing literals compile).
- Add `Annotation` TUI pane (append after Graph; key `'a'` selects Annotations pane? note
  main.blood uses `--` args; key handling 1-9/0 currently; choose `'a'` key or `:pane annots`;
  command `pane annotations` aliases `annots`/`annot`/`notes`; compact tab label e.g. `"Ann"`,
  ensure 60-col layout tests pass). Pane lists all annotations sorted by address (comments,
  flags, bookmarks; format e.g. `0xADDR comment: text`, `0xADDR flag name (size)`,
  `0xADDR bookmark: label`; list selection j/k/wheel, Enter seeks to addr and switches to
  Disassembly like Functions pane; row click/selection behavior consistent).
- Console commands:
  - `comment <addr> <text>` (aliases `c`? avoid conflict; use `comment`/`note`): parse addr via
    existing `parse_addr`; rest text trimmed; calls engine.add_comment; status shows error or
    count; empty text Invalid.
  - `uncomment <addr>` removes comment at addr; status removed/not found.
  - `flag <addr> <name>` (optional size `flag <addr> <size> <name>`? Keep simple: size 1 when
    omitted, or `flag <addr> <size> <name>` documented): parse; set_flag; status.
  - `unflag <name>` remove_flag.
  - `bookmark <addr> <label>` / `unbookmark <addr>`.
  Update `:help` command list; parse_command tests for each verb and invalid/empty argument.
  Malformed addr/text returns `.Invalid` or status error; keep command text length cap 256.
- Save/load project v3:
  - `write_project` includes current `s.annotations` via protocol conversion helpers (engine
    annotations -> Project*Out using sorted_*); load_project_into restores annotations from v3
    (rebuild via engine API or conversions; invalid annotation errors -> status "invalid
    project file" or skip? Prefer atomic: build new annotations first; if error keep old state
    and set status). v1/v2 loads reset annotations empty as today.
- Draw pane header `[Annotations]` and rows; empty state shows cleanly; no crashes with empty
  annotations/remote/no image.
- Tests: command parsing for comment/uncomment/flag/unflag/bookmark/unbookmark/pane
  annotations; local /bin/ls console add comment/flag/bookmark -> Annotations pane lists rows
  (`[Annotations]`), Enter seeks to addr, remove commands update list; save/load project v3
  round-trips annotations; existing pane/layout/60-col/compact tab tests pass; run PTY script.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Editing sync with remote daemon annotations, mouse clicking annotation rows beyond selection
(optional), annotation editing UI dialogs, flags overlapping ranges visualization.
