# WS-2.10 — TUI Pseudocode pane / console command

## Goal
Surface the new pseudo-C renderer in the TUI: a `Pseudocode` pane showing
`engine.render_x86_at(img, analysis, seek)` for the current seek (or a `:pseudo [addr]`
console command), scrollable/readable, refreshed on seek/load, with headless tests and
PTY check.

## Background / references
- `packages/engine/pseudocode.blood` (`render_x86_function`, `render_x86_at`,
  `function_summary`), `anal.blood` (`analyze`), `app.blood` (UiState panes, draw layouts,
  `refresh_local_views`/`views_changed`, console execute_command, load/save, annotations/graph
  panes and `pane_lines`/selection rendering; `command.blood` Pane enum/parse names).
- `packages/blure.tui/app_tests.blood` (headless TestApp tests, 60-col compact labels,
  pane_len helpers).
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.10-tui-pseudocode.md` (this brief)

Must not edit engine/MCP/protocol packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Add `Pseudo` pane (append after Annotations to preserve existing pane indices/tab tests;
  compact tab label e.g. `"Pse"`; key? existing keys 1-9,0,a used; choose key `'p'` or `'d'`?
  document; command `pane pseudo` / `p pseudo` aliases `pseudocode`/`decomp`; console `:pseudo`
  command maybe selects pane + sets seek if addr given).
- UiState cache `pseudo: Vec<str>` (lines) or `pseudo_text: str` + addr; computed in
  `refresh_local_views` when local x86-64 image: analysis = engine.analyze(img) (maybe already
  computed in refresh_local_views? inspect; avoid duplicate heavy analysis if can reuse? it
  currently calls analyze for xrefs; use that analysis), text = engine.render_x86_at(img,
  analysis, s.seek) ?? "no x86-64 function at 0x<hex>" (non-x86 images show notice); split
  lines for display/window scrolling using existing content pane line slicing/selection
  mechanics (no selection/jump needed; j/k or PgUp/PgDn? follow existing content panes window).
- `:pseudo [addr]`: optional addr parsed via parse_addr (invalid -> Invalid); if provided set
  seek=addr and switch pane Pseudo; else just switch; status "pseudocode at 0x..."; empty image
  status "no binary loaded". Remote mode: no local image -> show notice/empty (document; no
  protocol RPC).
- Draw `[Pseudo]` header/tab; scroll with existing j/k disassembly/content cursor or
  selection offset; clamp window; render lines clipped to content width (avoid control chars;
  renderer outputs safe ASCII/UTF-8; optionally sanitize control).
- Tests: parse_command `pseudo`/`pseudo 0x1000`/`pane pseudo`/`p pseudo`; key switches;
  local `/bin/ls` load + seek entry (maybe entry function exists) -> Pseudo pane draws
  `[Pseudo]` and expected header/instr line like `sub_`/`{`/`return;`/`loc_` (assert non-empty
  and contains function/pseudo markers); j/k scroll changes window when text longer; `:pseudo
  addr` seeks; missing/empty state graceful; 60-col compact layout tests pass; PTY script.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Interactive decompiler editing, remote pseudocode RPC, other arch pseudo-C, syntax coloring.
