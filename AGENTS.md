# Agent instructions

This is a Blood workspace that ports Cutter (C++/Qt) and rizin (C) to native Blood, replacing the
GUI with a TUI (`blure-tui`) and adding an MCP server (`blure-mcp`).

## Before writing code

1. Put Blood on PATH: `export PATH="$HOME/.blood/bin:$PATH"` (version `0.0.25` is pinned).
2. Read, in order:
   - `docs/BLOOD_NOTES.md` — Blood 0.0.25 syntax, compiler gotchas, and workarounds discovered
     in this repo.
   - `docs/ARCHITECTURE.md` — package boundaries and interfaces.
   - `docs/WORKSTREAMS.md` and the brief you are implementing (`docs/workstreams/WS-*.md`).
3. For language details run `blood guide language`, `blood guide std`, `blood guide effects`,
   `blood guide packages`, `blood guide ffi`; or read Blood's agent skill at
   https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md.

## Commands

```sh
blood pkg lock                  # after changing package.blood deps/grants
blood check [PATH...]           # fast type/ownership/effects check
blood test [PATH_OR_NAME...]    # run tests (exit 2 if no test matches)
blood lint [--fix]
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui
```

## Rules

- **Stay in your workstream's file scope.** Do not edit another workstream's package or the
  frozen shared interfaces (`packages/engine/types.blood`, protocol DTOs) without updating the
  docs and calling it out in your summary.
- **Native Blood only.** No C/C++ FFI to Cutter/rizin libraries. Blood packages that wrap
  platform calls (`tui`/`terminal`) are fine.
- **Every non-trivial change has a test.** Put tests in sibling `*_tests.blood`. Wrap tests
  that touch the real filesystem in `provide { std.sys.Host } { ... }`. TUI tests use
  `tui.TestApp` (headless, no terminal). Malformed-input tests are required for parsers.
- **Treat binaries and MCP input as untrusted.** Bounds-check every read; use
  `v.text_untrusted` for file-derived strings in TUI; never trust JSON field values.
- **Never weaken or delete existing tests** to make a build pass. Never commit binaries in
  `dist/`. Never commit secrets, tokens, keys, certificates or credentials anywhere (including
  Markdown docs/handoff); run `python3 scripts/check_secrets.py` before pushing.
- **Finish gate:** `blood check`, `blood test`, and build both binaries before reporting done.
  Report what you did not test and any risks.

## Common traps (full list in docs/BLOOD_NOTES.md)

- Binary package entries must be `pub fn main() -> u8`; a non-`main` entry using host services
  fails 0.0.25 codegen with `[solve] unsupported generics`.
- `let` is mutable; there is no `let mut`. No semicolons, no `/* */` comments.
- Return type comes before `needs`/`fails`: `fn f() -> U needs { S } fails { E }`.
- Indexing a borrowed `Vec` yields a view: `.clone()` before storing it, or
  `std.slice.to_vec(slice)` for `[T]` → `Vec<T>`.
- `catch` arms must be reachable from the body's failure set (`unreachable_catch_arm`).
- `blure.tui` needs `ffi: Ffi {}` and `caps: [.Env], allow_ffi: true` on its `tui` dep; the
  transitive `terminal` grant lives in `workspace.blood`. `mcp.stdio` needs `caps: [.Stdio]`.
