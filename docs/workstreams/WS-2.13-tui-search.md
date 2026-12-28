# WS-2.13 — TUI string search and RISC-V display support

## Goal
Add a Blood-native console search command that filters the Strings pane and jumps to matches
(with clear), and teach the TUI to use the engine decoder for RISC-V architectures.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`

## Work items
1. Extend `Command` with `Search(str)` and parse `search [text]` / `find [text]`; empty text
   clears the filter.
2. Add `search_query` to `UiState`; filter Strings sidebar rendering, item count, selection,
   Enter-to-seek and row click indexes through matching strings.
3. Show the active query in the pane title/status; update console help text.
4. Recognize `riscv32`/`riscv64` in TUI arch support checks (used by local disassembly, remote
   sync and Enter-to-open-disassembly).

## Acceptance tests
Command parser tests, headless `tui.TestApp` test covering search filtering, Enter jump to the
first match, clearing, and architecture-name support assertions.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Search across bytes/disassembly, case-insensitive/regex search, xrefs pane, graph/decompiler
panes, keymap/themes/config.
