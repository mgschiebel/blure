# Blood 0.0.25 notes and gotchas

Everything here was learned against Blood `0.0.25` (`workspace.blood` pins it). Blood is
pre-alpha with no backward-compatibility before 1.0; re-verify when upgrading and update this
file. The upstream agent skill is at
<https://github.com/anomalyco/blood/blob/dev/skills/blood/SKILL.md>; `blood guide <topic>` is the
offline reference.

## Toolchain

- Install: `curl -fsSL https://blood-lang.org/install.sh | sh`, then
  `export PATH="$HOME/.blood/bin:$PATH"`. `blood --version`.
- `blood pkg lock` after changing any `package.blood` deps/grants. `.blood/` cache is ignored.
- `blood check` does not catch codegen/solve gaps; `blood build` does. Always build binaries for
  a final gate.
- `blood test` exits **2** when no test matched the filter. Tests live in sibling
  `*_tests.blood` files or inline `test "..." { ... }` blocks.
- `blood lint` reports naming/style advice (`blood-lint.json` enables the lexicon).

## Entry points (important compiler bug)

A binary package's `entry` must be `pub fn main() -> u8`. In 0.0.25, a non-`main` entry that
reaches host services fails at build time with:

```
[solve] unsupported generics (pkg:pkg.some_entry)
```

`blood check` accepts it; only `build`/`run` fail. A package can have only one `pub fn main()`
used as its `entry`; put binaries in separate packages (`cutter.mcp`, `cutter.tui`) rather than
adding extra entry functions that need host services.

Related upstream issue: <https://github.com/anomalyco/blood/issues/5277> (`?`/`catch` on error
types with type arguments hits the same raw `unsupported generics` gap).

## Syntax reminders

| Write | Not |
|---|---|
| `let x = 0` then `x += 1` | `let mut x` (removed; `let` is mutable already) |
| `pub fn f(x: T) -> U needs { S } fails { E }` | `needs`/`fails` before `-> U` |
| `//` or `///` comments | `/* ... */` (rejected) |
| one statement per line, no `;` | trailing semicolons |
| `"$name"` / `"${expr}"` | `+` on strings (use `s.push(t)`) |
| `.Some(x)`, `.None`, `.Ok(x)`, `.Err(e)` | `Option.Some { value: x }` |
| `x.to_u64()`, `x.to_u16()` | `as` casts |
| `std.u64.MAX` | `u64::MAX` |
| `'q'`, `0x7f` | typed literal suffixes like `10u8` in most contexts |
| `v.text_untrusted(s)` for external strings | `v.text(s)` on binary-derived text |

Derives: `@derive(Copy)`, `@derive(Eq, Show)`, `@derive(std.Json)` are the ones used here.
`std.Json` structs with `Option<T>` fields decode a missing key as `.None` automatically;
`@std.Json(deny_unknown_fields)` rejects extra keys.

## Errors, effects, `?`, `catch`

- `?` propagates failures or `Option::None` (only in Option-returning functions).
- `??` gives a default for failure or `None`; right-associative.
- `catch { ErrorType { .. } => value }`; use `_ => ?` to re-raise, or `return` inside an arm to
  leave the function. `std.Malformed` catches UTF-8 failures.
- `unreachable_catch_arm`: every arm must be reachable from the function's failure set. If a
  call cannot actually fail (for example a generic whose closure does not fail), remove the
  `catch`/`?` rather than keeping a dead arm.
- `main() -> u8` can either declare `fails { ... }` and let Blood print uncaught failures, or
  wrap the body in `try { ... } catch { ... => { eprintln(...); 1 } }` (the pattern used in
  `cutter.mcp/main.blood`). If `main` catches every failure, do not add an unreachable catch
  arm in `main`.
- `std.sys.Stdio.write_out` takes `[u8]`; a `str` coerces. `write_out(...)?` needs
  `needs { std.sys.Stdio }` and `fails { std.sys.IoError }`.

## Ownership / references

- Reading `img.symbols[i]` where `img` is a read parameter yields a **view** borrowing `img`.
  Cloning before storing: `out.push(sym.clone())`.
- Slices `[T]` → owned `Vec<T>`: `std.slice.to_vec(slice)` (requires `Clone`; `u8` is fine).
- `let .Some(x) = opt else { return ... }` works for early exits; inside `Functions` that only
  read, `x` is a view, not a move.
- Moving into a returned struct: make the parameter `move x: T` or `.clone()` it. A read
  parameter cannot be moved out (`moved_read_param`).
- `std.Vec.sort_by_key { x => x.addr }` with a non-failing closure does not fail; do not attach
  `catch { _ => () }`.

## Packages, caps, grants

- Package names use ASCII letters/digits/`_`/`.`; hyphens are rejected (`cutter.mcp`, not
  `cutter-mcp`).
- Workspace members: `workspace.blood` → `Workspace { members: ["packages/*"] toolchain: "0.0.25" }`.
  Workspace member deps in member `package.blood`: `Dep { name: "engine" }`.
- Add external packages with `blood pkg add <name>`; it prints the exact `Dep` and needed
  `Grant` lines. Put transitive grants in `workspace.blood`; a grant's `via` must start at a
  root dep that some member declares, otherwise `pkg lock` errors:
  `the grant's via must start at a root Dep, not tui`.
- `cutter.tui` currently needs:
  - `ffi: Ffi {}` in its `package.blood`;
  - `Dep { name: "tui", source: .Blood, caps: [.Env], allow_ffi: true }`;
  - in `workspace.blood`:
    `Grant { via: ["tui", "terminal"], caps: [.Env], allow_ffi: true }`.
- `mcp.stdio` needs `Dep { name: "mcp.stdio", source: .Blood, caps: [.Stdio] }`.
- Tests that use host services need a provider: `provide { std.sys.Host } { ... }`. For
  in-memory FS tests use `provide { std.sys.MemFs } { ... }`.
- A library package can depend on `binfmt` with `Dep { name: "binfmt", source: .Blood }`
  (no caps needed; `binfmt` is pure, `caps: []`).

## MCP package (`mcp`, `mcp.stdio`)

- `mcp.Session` is a sans-I/O state machine: `session.feed(line_bytes)` → `Option<mcp.Event>`;
  replies queue via `session.reply_*`; outbound frames are drained with
  `session.take_outbound()` or by `mcp.stdio.Runner`.
- Working server shape (see `packages/cutter.mcp/main.blood`):
  `Catalog.new(tools: [...])`, `Session.new(Config.new(name, version), catalog)`,
  `mcp.stdio.Runner.new()`, loop `runner.next(mut session)?` matching `.Some(.CallTool(call))`,
  `let _ = session.reply_tool(call.id, move result)`.
- `runner.next` returns `Option<mcp.Event> needs { std.sys.Stdio } fails { mcp.stdio.Error }`.
  Use a `while ... is .Some(event)` or `loop` + `match`; `main` catches `mcp.Error`,
  `mcp.stdio.Error`, and any `IoError` you allow to escape.
- Tool results: `mcp.Tool.Result.text(str)`, `.error(str)`, or
  `.structured<T: std.Json>(value)`. `structured` can fail `mcp.Error`; use
  `?? mcp.Tool.Result.error("failed to encode result")`.
- Arguments: `call.decode<T>()` fails `std.json.Bad`; catch it and return a useful
  `Tool.Result.error`.
- `mcp.Schema.parse(r#"..."#)?` validates strict JSON with top-level `"type": "object"`.
- Supported protocol versions: `2025-06-18`, `2025-11-25`, `2026-07-28`. Test with an
  `initialize` + `notifications/initialized` + `tools/list` + `tools/call` pipeline over stdin.

## TUI package (`tui`, `terminal`, `ui.tokens`)

- `packages/cutter.tui/main.blood` is the reference app shape:
  `provide { std.sys.Host, std.os.Libc, std.os.ExitCleanup, terminal.HostSys,
  terminal.TermWakeCtlSys } { ... }`, `tui.Runtime.new<Msg>(cols, rows, ui.tokens.Theme.Dark,
  terminal.caps_from_env(), config)`, `terminal.WakeChannel.open()`,
  `std.sync.Channel.new<Msg>(16)`, `tui.run(...)` with draw/update/on_event closures.
- `RunConfig { title: "..." }`; other fields have defaults.
- Views: `v.col(tui.Box { padding: .all(1) }) { mut v => ... }`; leaves `v.text(s, .{ bold: true })`,
  `v.button(key, label, msg, options?)`; `v.text_untrusted(s, options)` for external strings
  (it sanitizes terminal hazards).
- Headless tests: `let app = tui.TestApp.new<Msg>(cols, rows)`, `app.draw { mut v => draw(state, mut v) }`,
  `assert app.contains("...")`; `app.press(terminal.KEY_ENTER, 0)` returns `Option<u32>` index
  into `app.rt.view.msgs` for buttons. No terminal is needed in `blood test`.
- `std.os.args()` returns user arguments only; `args[0]` is the first argument, not argv[0].
  Check `args.len() > 0` before indexing.
- For long lists use `tui.VList` (Fenwick-tree virtualized list) inside `v.scroll`; for the first
  shell we render a bounded preview.

## Testing cheatsheet

- `let .Some(v) = opt else { return ... }` is let-else; the left side must be a pattern
  (`let v = expr else {}` is a syntax error).
- `try { expr? } catch { Type { .. } => ... }` is an expression; do not wrap it in `match`.
  Named struct errors work as catch patterns (`std.Malformed { at } => ...`). A catch-all
  `_ =>` that only `return`s an error value can trip `silent_catch` lint; name the error type.
- `if (a is .Foo) || (b is .Bar)` — parenthesize `is` patterns under `||`.
- `Image.read_upto(addr, max)` returns up to `max` bytes (stopping at section end); use it for
  instruction fetch/hexdump near the end of a section. `Image.read_at` requires the exact length.

```blood
test "reads a real ELF" {
    provide { std.sys.Host } {
        let img = engine.load("/bin/ls") ?? engine.Image.from_bytes("missing", move Vec.new())
        assert img.info.format is .Elf64
    }
}
```

- `provide { std.sys.Host }` works in `test` blocks; without it, host FS access is refused at
  check time (`needs { std.sys.Fs }` / missing provider).
- Synthetic malformed inputs should be tested with plain byte arrays:
  `let bytes: Vec<u8> = std.bytes.of_str("not an elf")` then `engine.Image.from_bytes(...)`.
