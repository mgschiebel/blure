# WS-1.6 — TUI pane shell

## Goal

Turn the minimal `cutter-tui` shell into a navigable multi-pane terminal workspace: sidebar
panes for sections/functions/imports/exports/strings, a main hexdump/disassembly pane, a status
bar, keyboard navigation, and a headless test harness for pane rendering. This is the layout
foundation for future Cutter widget parity.

## Background / references

- Current UI: `packages/cutter.tui/{main.blood, app.blood, app_tests.blood}`.
- Blood `tui` package README + INTERFACE.md in the package cache
  (`~/.cache/blood/v1/pkgs/*/README.md` matching `tui`): `tui.Runtime`, `tui.View`, `tui.Box`,
  `v.col`/`v.row`/`v.scroll`, `tui.VList`, `tui.TestApp`, `tui.kit` widgets (table/panel/
  status_bar/key_hints), `tui.text_input`.
- Engine APIs: current `engine.Image`; WS-1.4 `engine.analyze(img)` may add functions/xrefs;
  WS-1.3 `engine.disassemble_x86_64` may add disassembly. Use what exists at merge; if missing,
  show symbol-based functions and a "disassembly pending" placeholder.
- Upstream Cutter widgets list: `docs/UPSTREAM.md`. Panes should map 1:1 to future widgets.

## File scope

Own:

- `packages/cutter.tui/**` (all files: `main.blood`, `app.blood`, `app_tests.blood`, new
  `panes/*.blood`, `keymap.blood`, `theme.blood` as needed).

Do not edit `packages/engine/**` or `packages/cutter.mcp/**`.

## Interfaces

Suggested state/architecture (adapt as needed, keep drawing pure from state):

```blood
@derive(Copy, Eq)
pub enum Pane {
    Sections, Functions, Imports, Exports, Strings, Hexdump, Disassembly
}
```

- Sidebar list shows the active list pane (tabs or cycle keys `1`–`6`/`Tab`); `j`/`k` moves
  selection, `Enter` opens/uses the selection (e.g. jump cursor to selected function/section/string);
  main pane shows hexdump at seek (and disassembly if available); status bar shows file path,
  format/arch, entry, seek, pane, selection count; `q` quits; `?`/footer shows key hints.
- Use `tui.VList`/scroll for long lists (sections 29+, symbols 131+, strings 650+ on /bin/ls)
  rather than rendering everything; keep rendering bounded.
- All external strings (symbol names, section names, string values) must use
  `v.text_untrusted`.
- Loading: `cutter-tui <path>` (already in `main.blood`); missing file shows an error state.
- Keep `UiMsg`/`update`/`on_event` or an equivalent clear event model; keep `draw` a pure
  function of state for headless testing.

## Work items

1. Refactor `app.blood` into: `UiState` (image, path, seek, active pane, per-pane selection,
   status), `keymap.blood` (chord → action mapping), `panes/*.blood` (draw functions per pane),
   and thin `draw`/`update`/`on_event` glue.
2. Implement list panes: Sections, Functions (from `img.functions()` or analysis), Imports
   (symbols with import=true), Exports (defined global/weak), Strings (`img.strings`).
   Selection + scrolling; Enter updates seek to selected address and switches/keeps main pane.
3. Implement Hexdump pane scrolling around seek (j/k, page keys), and a Disassembly pane that
   uses WS-1.3 if available or shows a placeholder ("disassembly unavailable until WS-1.3")
   with symbol list nearby.
4. Status bar and key hints; optional command console input (`:`/`/` using `tui.text_input`)
   deferred to WS-2.13 unless trivial — do not block on it.
5. Headless tests in `app_tests.blood` using `tui.TestApp`:
   - Render with `/bin/ls` (under `provide { std.sys.Host }`): contains `cutter-tui`, `ELF64`,
     sections/imports strings, status/key hints.
   - Missing file state renders an error message.
   - Pane switching updates visible content (drive keys via `app.press`/`TestApp` or call
     update directly if events are hard to synthesize; document test approach).
   - Long list does not render all 650 strings (assert bounded; e.g. count of occurrences or
     frame size).
   - Keys: q returns quit, j/k changes selection/seek.
6. Keep startup fast; no allocations that grow unbounded; reuse state buffers where practical.

## Acceptance tests

- `blood test packages/cutter.tui` and full `blood test` pass.
- `blood build cutter.tui.main -o dist/cutter-tui` builds.
- Headless `TestApp` tests cover each pane and missing-file error.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check packages/cutter.tui
blood test packages/cutter.tui
blood check
blood test
blood build cutter.mcp.main -o dist/cutter-mcp
blood build cutter.tui.main -o dist/cutter-tui
```

## Out of scope

- Remote backend connection (`--connect`), graph view, decompiler pane, console command
  interpreter, themes/preferences, mouse support, split layouts.
