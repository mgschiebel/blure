# WS-2.13 — TUI Classes/Vtables pane

## Goal
Add a TUI Classes/Vtables pane showing recovered C++ classes, vtable addresses, typeinfo
addresses and resolved method slots (`engine.extract_vtables` + `vtable_methods.blood`),
with Enter-to-seek and headless tests.

## Background / references
- `packages/engine/classes.blood` (`extract_vtables(img) -> Vec<VtableInfo { class_name,
  vtable_addr, typeinfo_addr, methods }>`), `vtable_methods.blood` (`resolve_vtable_methods(img)
  -> Vec<VtableMethod { class_name, vtable_addr, slot_index, target, symbol, demangled }>`),
  `rtti.blood` optional.
- `packages/blure.tui/app.blood` (existing panes like Types/Annotations/Graph, pane enum,
  draw layout/tab labels, selection/Enter behavior, refresh local views; local-only data
  limitation for remote documented), `command.blood` (Pane enum/parse names; add aliases
  `classes`/`vtables`/`cls`/`vtable`/`v`), `app_tests.blood`.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.13-tui-vtables-pane.md` (this brief)

Must not edit engine/MCP/protocol/other TUI files, main.blood, package.blood, README/docs/
handoff. Do not weaken tests.

## Behavior
- Add `Vtables` pane (append after Pseudo/Graph/Annotations preserving existing pane indices;
  compact tab label e.g. `"Vt"`; key? choose `'v'` if free or command-only; check existing
  keys; command `pane vtables`/`p vtables` aliases; document key in footer/help if added).
- UiState cache or compute on refresh: local image -> `engine.extract_vtables(img)` and
  `engine.resolve_vtable_methods(img)`; render rows per class/vtable:
  first row `class <class_name> @ 0x<vtable_addr> typeinfo=0x<...>` then indented method rows
  `[slot] 0x<target> <demangled or symbol or "?">` (or a concise combined row if each vtable
  has method rows; support scrolling/selection across rows). Build deterministic ordered list
  aligned with engine results; remote mode/no image shows notice/empty. Cap rows/lines
  gracefully (engine already caps methods; clamp display window using existing content pane
  mechanics).
- Selection/Enter: Enter seeks to selected row's address (vtable/typeinfo/method target) and
  switches to Disassembly (or keeps existing Graph/Types behavior documented); j/k/mouse wheel
  scroll rows; clicking row selects.
- Tests: parse_command pane aliases; on `/bin/ls` (ELF likely no C++ vtables) pane opens and
  draws `[Vtables]` empty notice, no crash; to test non-empty, construct synthetic Image with
  `_ZTV` symbol/vtable bytes + method slot symbols/relocs in test and load_state? `load_state`
  reads file; can craft UiState with synthetic Image manually or write temp ELF bytes via
  existing test fixture patterns; assert class row and method row contain class name/address/
  symbol/demangled and Enter seeks to expected address. Also empty/remote state graceful;
  existing pane tests/60-col compact layout pass; PTY script.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
RTTI base hierarchy display, editing/naming methods, remote protocol additions, mouse click
on indented method row beyond existing row click semantics (optional if easy).
