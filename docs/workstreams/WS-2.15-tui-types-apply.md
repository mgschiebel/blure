# WS-2.15 — TUI applied types (apply/remove type at address)

## Goal
Close the TUI types gap: add console commands to apply a parsed C type to an address and list
applied type associations in the Types pane (alongside parsed type names/fields), matching
the MCP session type/apply workflow and persisting applied types via existing project v3/v2?

## Background / references
- `packages/engine/ctypes.blood` (`TypeDef`, `TypeField`, `TypeKind`, `parse_c_types`),
  `packages/blure.mcp/types_tools.blood`/`state.blood` (`AppliedType { addr, name }`, apply
  validation, listing with sizes/alignments).
- `packages/blure.tui/app.blood` (UiState `types: Vec<TypeDef>`, Types pane drawing, console
  commands `type <C decl>`; project v3 persistence stores types; applied types are NOT in TUI
  yet), `packages/blure.tui/command.blood`, `app_tests.blood`.
- `packages/protocol/protocol.blood` `ProjectFileV3` includes `applied_types` (TUI save
  currently writes empty applied_types and ignores loaded applied types — check wave 8/10
  changes; if project DTO has applied types, TUI can persist them too without protocol edits;
  inspect exact fields/helpers).
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-types-apply.md` (this brief)

Must not edit engine/MCP/protocol packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Add `pub applied_types: Vec<AppliedTypeEntry>` (define local `@derive(Eq, Show) pub struct
  AppliedTypeEntry { pub addr: u64, pub name: str }` in app.blood or reuse struct if a TUI-local
  one exists) to `UiState` defaulting empty; initialize in all literals/tests/load_state/
  start_remote; when `type` command parses declarations, keep existing behavior; applying a
  type checks it exists in `s.types` by name (error status if not found) and replaces existing
  applied entry at same addr (or appends), status "applied <name> at 0x<addr>".
- Console commands:
  - `apply <addr> <type-name>`: parse_addr + type lookup; update applied_types; status.
  - `unapply <addr>`: remove association at addr; status found/not found.
  - `applied`: maybe switch pane to Types; or just list in Types pane; document.
  Update `:help`.
- Types pane rendering: show both parsed types (existing names/fields) and applied entries
  formatted e.g. `applied 0xADDR <type> size=N align=M` with selection address? Selection
  currently index-based over parsed types; extend pane listing to include applied rows at top
  or bottom deterministically (document; existing tests assert type names/fields visible —
  keep them visible; do not break pane_len/selection tests). Enter on applied row seeks to its
  addr (optional documented).
- Project save/load: include applied_types in save (if ProjectFileV3 has field already, fill
  from state.applied_types via protocol DTO conversion/helper), load restores applied types
  from v3 (atomically; ignore/reject invalid?) while keeping v1/v2 fallbacks; add tests
  round-tripping a parsed type + apply in TUI save/load.
- Tests: parse_command for apply/unapply (valid/invalid/empty args); `/bin/ls` console parse
  `type struct Pair { int a; int b; };` then `apply 0x1000 Pair` -> Types pane contains
  `applied` / `Pair` / address; `apply` unknown type error; replace same addr; `unapply`
  removes; project save/load restores applied_types; existing tests/PTY pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Remote applied-type RPC, type memory preview/dereference display, editing parsed types/removal,
bitfield layout rendering.
