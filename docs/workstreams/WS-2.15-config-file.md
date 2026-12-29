# WS-2.15 — Persisted config file model

## Goal
Add a pure, bounded configuration model with defaults and JSON load/save helpers so MCP/TUI
config can be persisted (session defaults, theme/keymap/layout placeholders) instead of being
session-local only.

## Background / references
- Existing MCP session config: `packages/blure.mcp/state.blood` (`SessionConfig
  default_disasm_count`, `default_hexdump_len`, `default_read_len`) and `config_tools.blood`.
- `packages/protocol/project.blood`/`Packages/engine/ctypes.blood` for JSON-derived struct
  style; `std.json.encode/decode` usage in `packages/blure.mcp/project.blood`.
- `docs/DECISIONS.md` (native JSON/TOML config, no rizin compatibility), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/config.blood`
- NEW `packages/engine/config_tests.blood`
- NEW `docs/workstreams/WS-2.15-config-file.md` (this brief)

Must not edit MCP/TUI packages, existing engine files, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show, std.Json)
pub struct Config {
    pub default_disasm_count: u64
    pub default_hexdump_len: u64
    pub default_read_len: u64
    pub theme: str
    pub keymap: str
    pub layout: str
}

pub const MAX_CONFIG_TEXT: u64 = 65536

pub fn Config.default() -> Config   // 16 / 64 / 64, theme "dark", keymap "default", layout "wide"

/// Validates and clamps/validates fields: counts must be 1..=4096/1048576 as appropriate,
/// strings non-empty and <= 64 bytes without control chars; returns error message on invalid.
pub fn Config.validate(c: Config) -> Result<bool, str>

/// Serializes config to JSON text (bounded <= MAX_CONFIG_TEXT; valid config assumed/checked).
pub fn Config.to_json(c: Config) -> Result<str, str>

/// Parses JSON text into Config; accepts missing fields using defaults? Document chosen
/// behavior (recommended: decode exact JSON struct with unknown fields denied; fallback parse
/// per-field defaults is optional). Rejects oversized text and invalid values.
pub fn Config.from_json(text: str) -> Result<Config, str>

/// Loads/saves files via std.sys.Fs; missing file returns defaults for load; errors are
/// clear messages.
pub fn Config.load_or_default(path: str) -> Config needs { std.sys.Fs }
pub fn Config.save_file(c: Config, path: str) -> Result<u64, str> needs { std.sys.Fs }
```
Prefer struct-level `std.json` with `@std.Json(deny_unknown_fields)` on a private helper if
needed; ensure error messages never trap. Save writes atomically/bounded (just Fs.write of
validated JSON bytes, returning byte count; optionally test file roundtrip under
`provide { std.sys.Host }` with a `/tmp/opencode/...` path).

## Work items
1. Define Config with Json derive, defaults and validation rules (bounds/empty/control/len).
2. Implement to_json/from_json with `std.json.encode/decode`, MAX_CONFIG_TEXT cap, validation
   on decoded values, consistent error messages; document behavior for missing/extra fields.
3. Implement load_or_default (missing file -> default; malformed -> default with validation
   documented/status lost?) and save_file (validate before write; return error string).
   Keep effect signatures (`std.sys.Fs`) only on file helpers so in-memory tests don't need
   Host.
4. Tests: defaults valid; validation rejects 0/over-cap counts, empty/long/control strings;
   JSON roundtrip deterministic and rejects malformed/oversized/unknown/invalid values;
   file save+load roundtrip and missing file default under provide Host.

## Acceptance tests
`packages/engine/config_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring config into MCP/TUI/theme rendering/keymap engine/project files, TOML parsing, CLI flags.
