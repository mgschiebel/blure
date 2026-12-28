# WS-2.7 — TUI types pane and console type parser

## Goal
Parse C type declarations from the TUI console (`:type <decl...>`) and display parsed types in a
ninth pane (`9` / `pane types`), with parse errors shown in the status bar.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- `docs/*`, `README.md`, `handoff.md`

## Work items
1. Add `Command.Type(str)` parsed for `type`/`ctype`/`parse-type` with non-empty source.
2. Add `Pane.Types` at index 8, key `9`, tab cycle mod 9, compact tab label, footer/narrow
   hints, `pane types`/`type`/`ty` aliases, sidebar list of `kind name size` rows with
   selection/click scrolling.
3. Add `types: Vec<engine.TypeDef>` to `UiState` (initialized in all literals); execute console
   command via `engine.parse_c_types`, append results, switch to Types pane, show count; on
   error show offset/message in status and stay usable.
4. Keep existing 8 panes/keys/tests and 60-col compact layout intact; add headless tests for
   console parse/list/error and key `9`/pane alias.

## Commands
`blood check`, `blood test packages/blure.tui`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries and run both PTY scripts.

## Out of scope
Displaying per-type field details/overlays, applying types to seek via TUI, editing/removing
types, persisted types in projects, virtualized lists for thousands of types.
