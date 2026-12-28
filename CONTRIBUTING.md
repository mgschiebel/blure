# Contributing to blood-cutter

Thanks for helping port Cutter to Blood! This is a large project; the work is split into
self-contained workstreams so multiple contributors (human or coding agent) can work in parallel.
Start with [`docs/WORKSTREAMS.md`](docs/WORKSTREAMS.md) and the briefs in `docs/workstreams/`.

By participating you agree to the [Code of Conduct](CODE_OF_CONDUCT.md). Contributions are
accepted under [AGPL-3.0-or-later](LICENSE).

## Set up the toolchain

Requirements (Blood `0.0.25`):

- Linux x86-64-v3 (Haswell/Zen or newer, glibc 2.27+) or Linux arm64, or macOS 15+ on Apple
  Silicon.
- Clang 16 or newer (`$BLOOD_CC` can point at a specific clang).
- Blood 0.0.25. The `workspace.blood` pins the version; `blood` will offer to install it.

```sh
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"
blood --version   # expect 0.0.25
```

If you use an agent (opencode or other), point it at [`AGENTS.md`](AGENTS.md) and
[`skills/blood`](https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md) in the Blood
repository. Run `blood guide` for syntax and `blood guide std` for standard-library signatures.

## Build, check, test

From the repository root:

```sh
blood pkg lock                                   # after changing any package.blood dependency
blood check                                      # type/ownership/effects check, all packages
blood test                                       # all tests
blood lint                                       # style/naming advice (also fixes with --fix)
mkdir -p dist
blood build cutter.mcp.main -o dist/cutter-mcp
blood build cutter.tui.main -o dist/cutter-tui
```

Run one package or test:

```sh
blood check packages/engine
blood test packages/engine
blood test 'cutter.tui.renders binary info'      # name substring match

# Headless TUI check over a PTY: keys, mouse, resize/SIGWINCH, clean exit (no display needed)
python3 scripts/verify_tui_pty.py dist/cutter-tui /bin/ls

# Headless remote check: TLS + auth + /rpc + /mcp + cutter-tui --connect over a PTY
python3 scripts/verify_remote_pty.py dist /bin/ls
```

`blood test` exits `2` when no test matches the filter. Tests that use host services need a provider: `provide { std.sys.Host } { ... }`. For

## Repository conventions

- **Packages** live under `packages/<name>/` and are listed by `packages/*` in `workspace.blood`.
  Package names use dots, never hyphens (`cutter.mcp`, not `cutter-mcp`).
- **Package boundaries are interfaces.** `engine` has no UI and no MCP dependencies. Frontends
  (`cutter.mcp`, `cutter.tui`) talk to `engine`; shared protocol types will live in their own
  package once the daemon/remote client lands.
- **One workstream per branch/PR.** Branch as `ws/<id>-<slug>` (for example
  `ws/1.3-x86-disasm`). Keep PRs focused on the workstream's file scope.
- **Tests with every non-trivial change.** New logic (branches, parsing, analysis, money/security)
  needs a test in a sibling `*_tests.blood` file. Do not weaken existing tests.
- **Blood style.** One statement per line, `//` or `///` comments only (`/* */` is rejected), no
  semicolons, `let` (not `let mut`), `pub` on exported items/fields, `@derive` rather than
  hand-written impls. Read `docs/BLOOD_NOTES.md` before writing Blood; it records compiler
  gotchas for 0.0.25.
- **No C/C++ FFI to upstream Cutter/rizin.** The port is native Blood from day one. Using Blood
  packages that wrap platform calls (for example `tui`/`terminal`) is expected; adding C sources
  or linking upstream libraries is not.
- **Never copy code from license-incompatible projects.** Porting behavior from Cutter/rizin is
  fine (see NOTICE); paste from GPL/LGPL-compatible sources only, and keep attribution notes.
- **Unsafe data is untrusted.** Binaries, strings, symbol names, and MCP arguments are
  untrusted input: bounds-check parsers, use `v.text_untrusted` for file-derived text in TUI,
  and never execute debuggee/remote content as Blood code.

## Workstream workflow

1. Pick a `TODO` brief in `docs/workstreams/` or open an issue using the workstream template.
2. Claim it by updating `docs/WORKSTREAMS.md` (or ask a maintainer) and create your branch.
3. Implement inside the brief's file scope. If you must change a shared interface
   (`packages/engine/types.blood` or a protocol DTO), note it in the PR and update the docs.
4. Run `blood check`, `blood test`, and build both binaries; add tests.
5. Open a PR using the template. Include what you did not test or what remains.

## Adding a dependency

Use `blood pkg add <name>` (it prints the exact `Dep` and any required `Grant` lines). Put
`Dep`s in the package's `package.blood`, `Grant`s for transitive capabilities in
`workspace.blood`, then run `blood pkg lock`. Commit `package.blood` and `package.lock`.

## Reporting bugs and security issues

- Normal bugs/features: open an issue with the templates.
- Security problems: see [`SECURITY.md`](SECURITY.md) — do not open a public issue for an
  exploitable flaw in the parsers, MCP server, or debugger.
