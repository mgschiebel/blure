# WS-2.15 — TUI config persistence and status/theme display

## Goal
Persist and load TUI preferences using the existing pure `engine.Config` JSON file model:
add console commands `saveconfig <path>` / `loadconfig <path>` (or `config save/load`),
store the loaded config in UiState, apply validated counts/labels (theme/keymap/layout stored
and shown in status/help), and cover with headless TUI tests.

## Background / references
- `packages/engine/config.blood`: `Config { default_disasm_count, default_hexdump_len,
  default_read_len, theme, keymap, layout }`, `Config.default()`, `validate`,
  `to_json`/`from_json`, `load_or_default`, `save_file` (`needs { std.sys.Fs }`), caps.
- `packages/blure.tui/app.blood` (`UiState`, console execute_command, save/load project
  commands that already need `std.sys.Fs`, disasm/dump lengths currently hard-coded 16/256 in
  `refresh_local_views`; apply config default_disasm_count for local disasm refresh and
  hexdump request length min/default if sensible, document; config stored in `UiState.config`).
- `packages/blure.tui/command.blood` (`Command` enum/parse_command), `app_tests.blood`.
- `packages/blure.mcp/config_tools.blood` for MCP save_config/load_config semantics/style;
  MCP session config defaults exist separately.

## File scope
- `packages/blure.tui/command.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-tui-config.md` (this brief)

Must not edit engine/MCP/protocol packages, `main.blood`, `package.blood`, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / behavior
- Add `pub config: engine.Config` to `UiState` defaulting to `engine.Config.default()` in all
  initializers/tests/load_state/start_remote; preserve existing literals.
- Commands:
  - `saveconfig <path>` (aliases `config save <path>` if easy): validate current config via
    engine.Config.validate; write via Config.save_file; status "saved config <path>" or error
    message; invalid/empty arg -> Invalid.
  - `loadconfig <path>` (aliases `config load <path>`): load via Config.from_json/load path
    (missing file -> status error or default? prefer error "cannot read config" consistent
    with light; document); invalid JSON/validation -> status error and keep previous config
    unchanged (atomic); success updates s.config and refresh_local_views so disasm count uses
    new setting; status includes theme/keymap/layout and counts.
  - `config` (no arg) shows current config summary in status (counts/theme/keymap/layout).
  Update `:help`.
- Apply `s.config.default_disasm_count` (clamped 1..=4096) and `default_hexdump_len`
  (clamped 1..=4096) in local refresh: disassemble count = config value (existing tests may
  assert 16 instructions; default Config matches 16/64; note existing refresh uses 16 and
  dump 256; changing dump length to config.default_hexdump_len=64 might break tests expecting
  256 bytes? Check app tests; choose applying disasm count only or keep dump max 256 with
  config default as requested len if >= existing; document and adjust tests if expectations
  changed — do not weaken). Remote sync TUI maybe uses protocol requests; keep existing remote
  behavior; config affects local only documented.
- Tests: parse_command for saveconfig/loadconfig/config aliases & Invalid args; local /bin/ls
  set config with custom theme/names? via saveconfig from default then modify file? Use Fs
  write JSON with custom counts/theme to /tmp/opencode, loadconfig, assert state.config values
  and status; invalid JSON/missing file keeps old config; saveconfig writes file that
  loadconfig round-trips; existing tests still pass; run PTY script.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run
`python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls`.

## Out of scope
Theme rendering/actual color palette switching, keymap remapping, config UI dialog, remote
config RPC, TOML.
