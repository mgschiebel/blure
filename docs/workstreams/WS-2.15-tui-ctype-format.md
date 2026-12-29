# WS-2.15 — TUI Types pane uses C declaration formatter

## Goal
Improve the TUI Types pane using the new `engine.format_c_type`/`format_c_type_summary`
helpers: display parsed types as readable multi-line C declarations with field offsets (instead
of flat one-line listings) while preserving selection/apply/jump behavior and headless tests;
also show applied-type summary lines consistently.

## Background / references
- `packages/engine/ctype_format.blood` (`format_c_type`, `format_c_types`,
  `format_c_type_summary`), `ctypes.blood` (`TypeDef`/`TypeField`).
- `packages/blure.tui/app.blood` (Types pane rendering/selection/pane_len/enter handling,
  applied_types added in wave 13; `draw` content lines; console `type`/`apply`/`unapply`),
  `packages/blure.tui/command.blood`, `app_tests.blood` (types pane tests around parse/apply).
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-ctype-format.md` (this brief)

Must not edit `command.blood` unless strictly required for rendering; prefer app.blood only
(with tests). Must not edit engine/MCP/protocol/other TUI files, README/docs/handoff.

## Work items / behavior
1. Read current Types pane rendering in `app.blood` (likely `pane_lines`/`draw_content` for
   `.Types` builds strings from `s.types` fields and `s.applied_types`). Replace/enrich type
   blocks: for each parsed type render `engine.format_c_type(t)` lines (split by newline) with
   indentation/selection highlighting for the type's header/summary; ensure `applied` entries
   shown at top/bottom as before with `format_c_type_summary` when matching type found or
   existing format.
2. Selection model: existing selection may index parsed types only or list rows; preserve/
   adapt carefully so existing tests (parse type then assert pane contains type name/fields,
   `apply` then contains applied/Pair/address, pane_len expectations, Enter behavior) still
   pass. Document selection indexing; if pane becomes multi-line per type, update pane
   scroll/selection math (`pane_len`, selection clamping, visible window slicing) accordingly
   and keep behavior working at 60x20 and 120x40.
3. Keep control chars safe: `format_c_type` already sanitizes; call it directly. Long types
   truncated by formatter; clamp lines.
4. Tests: parse representative struct via console `:type struct Pair { int a; int b; };`,
   assert Types pane shows formatted block (`struct Pair {`, `int a;`, `+0x0`/`+0x4`
   offsets, `};`), applied entry line; `format_c_type_summary` style applied line; multi-type
   scroll/selection works; existing types/applied tests adjusted only for format changes (do
   not weaken); PTY script pass.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Editing parsed types, bitfield visualization improvements, MCP format_type tool, syntax
highlighting.
