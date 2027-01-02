# Architecture

## Product shape

Two binaries, one shared engine:

- **`blure-mcp`** — MCP server with structured tools, plus the backend services daemon.
  - `blure-mcp` (default): newline-delimited JSON-RPC over stdio for local MCP clients.
  - `blure-mcp --listen ADDR`: remote MCP over HTTP/SSE (planned, WS-2.x).
  - `blure-mcp daemon --listen ADDR`: backend daemon serving TUI clients and MCP clients
    (planned, WS-2.x).
- **`blure-tui`** — terminal reverse-engineering workspace.
  - default: in-process engine (fast, no daemon required).
  - `--connect URL`: attach to a `blure-mcp` daemon or remote server (planned, WS-2.x).

```
                 +------------------------------+
                 |          engine              |  pure Blood library
                 |  bin | arch | anal | io | ...|  no UI, no MCP types
                 +--------------+---------------+
                                |
          +---------------------+----------------------+
          |                                            |
  +-------v--------+                          +--------v--------+
  | blure.mcp     |  <-- MCP + daemon        | blure.tui      |  <-- TUI
  |  stdio / http  |  <-- JSON-RPC            |  local / remote |
  +----------------+                          +-----------------+
```

`engine` must not depend on `blure.mcp`, `blure.tui`, or any UI/transport package. Frontends
depend on `engine` (and later on a shared `protocol` package for backend-neutral tool/model
DTOs).

## Current workspace packages

| Package | Kind | Deps | Purpose |
|---|---|---|---|
| `packages/engine` | library | `binfmt` | Binary model, ELF64/ELF32/PE/Mach-O/ROM loaders, formatting; Phase 4 adds `write_ops`, `session_db`, `heap_arena`, `reg_profile`, `task_model`, `function_vars`, `proc_list`, `layout`, `plugin_runtime`, `init_file` and extended `config`/`theme`/`keymap`/`project_multi` models |
| `packages/blure.mcp` | binary (`blure.mcp.main`) | `engine`, `mcp`, `mcp.stdio` | MCP stdio server + tools |
| `packages/blure.tui` | binary (`blure.tui.main`) | `engine`, `tui` | Terminal UI shell |

Landed Wave 2 (transports):

| Package | Kind | Deps | Purpose |
|---|---|---|---|
| `packages/protocol` | library | `engine` | Wire DTOs: `Snapshot`, `InstructionInfo`, RPC request/response structs |

```sh
blure-mcp                               # stdio MCP (handshake + modern eras)
blure-mcp --listen HOST:PORT --token T [--tls-cert FILE --tls-key FILE --tls-name NAME] [--tls-ca-out FILE]
blure-tui [path]                        # local engine
blure-tui --connect https://HOST:PORT --token T --ca CA.pem [path]
```

HTTP endpoints (all require `Authorization: Bearer T` except `GET /health`):
- `POST /mcp` — MCP JSON-RPC; `initialize` allocates an `Mcp-Session-Id` session; notifications
  return 202; other requests without an id use the shared `default` engine session. Requests
  with `Accept: text/event-stream` receive one-shot SSE-framed responses (`event: message`);
  sessions are isolated (cap 64) and `GET /mcp` returns 405 `Allow: POST` (no long-lived
  response API in the http package). `live_debug_*` tools control a real Linux x86-64 tracee
  (`blure.debug` ptrace dependency); the existing pure `debug_*` session model is unchanged. With
  `Accept: text/event-stream`, outbound messages are returned as SSE `event: message` frames
  (`Cache-Control: no-cache`); empty replies stay 202. Live sessions are capped at 64 (`503`
  beyond it); unknown ids return 404. `GET /mcp` returns `405` with `Allow: POST` (buffered HTTP
  only, no long-lived streaming).
- `POST /rpc/open` `{path}` → protocol `Snapshot`; sets the daemon engine session.
- `POST /rpc/snapshot` `{}` → current `Snapshot`.
- `POST /rpc/disassemble` `{addr,count}` → `{instructions:[InstructionInfo]}` (x86-64).
- `POST /rpc/read` `{addr,len}` → `{data:[u8]}` (≤1 MiB).
- `POST /rpc/xrefs` `{addr}` → `{xrefs:[{from,to,kind}]}` (incoming xrefs to `addr`).
- `POST /rpc/debug/{status,launch,attach,detach,kill,continue,step,registers,set_register,read_memory,write_memory,set_breakpoint,clear_breakpoint,backtrace}`
  — authenticated daemon live-debug RPC backed by the same `Server.live` ptrace state as the
  MCP `live_debug_*` tools (protocol DTOs in `packages/protocol/debug.blood`); plus
  `POST /rpc/data_xrefs` for x86-64 data/string xrefs (`packages/protocol/analysis.blood`).
- TLS: user-supplied cert/key or generated ephemeral P-256 CA+leaf for `localhost`; CA PEM
  written to `--tls-ca-out` (default `blure-mcp-ca.pem`) for `--ca` on the TUI.
- Security: bearer token required for `--listen` (or `BLURE_MCP_TOKEN`), TLS always on,
  loopback bind by default; remote binds are allowed but authenticated + encrypted. Blood
  crypto/TLS are unaudited pre-alpha (risk accepted per `docs/DECISIONS.md`).

Target expansion (as workstreams land):

```
packages/engine/
  types.blood        shared model (frozen interface; changes go through docs)
  bin.blood, format.blood
  bin/               per-format loaders (elf.blood, pe.blood, macho.blood, ...)
  arch/              per-architecture decode + format (x86_64.blood, aarch64.blood, ...)
  anal/              functions, blocks, xrefs, vars, classes, types
  io/                maps, seek, patching
  il/                ESIL/RzIL parse + emulation
  flags/, search/, sign/, demangle/, debug/, cmd/, config/, project/
packages/protocol/   backend-neutral JSON-RPC API DTOs and dispatcher (MCP + daemon + TUI client)
packages/core/       Cutter app layer: configuration, themes, keymap, layouts, plugins
```

## Engine data model (frozen for Wave 1)

Defined in `packages/engine/types.blood`. Workstream changes must extend, not rename/remove,
these without a documented contract change:

- `Image { info, data, sections, segments, symbols, strings, ... }`
- `BinaryInfo { path, format, arch, bits, little_endian, entry, image_base }`
- `Section { name, addr, size, offset, perms, kind }`
- `Segment { name, addr, size, offset, perms, kind }`
- `Symbol { name, addr, size, kind, bind, import }`
- `TextString { addr, text }`
- `Instruction { addr, size, bytes, mnemonic, operands }`
- `BasicBlock { addr, size }`
- `Function { name, addr, size, blocks }`

Planned model additions (Wave 1+): `Reloc`, `ImportRef` (library + name), `ExportRef`,
`Xref { from, to, kind }`, `IoMap`, `Flag`, `TypeDef`, `ClassDef`, `EntryPoint`, `DebugState`.
Landed in Wave 1: `Reloc`, `Xref`, `XrefKind`, `Analysis`, `Instruction.target`, and `Image`
fields `relocs`, `needed_libs`, `interp`, `soname`. Keep all types owned values (no borrowed
views in stored models); use `.clone()` or `std.slice.to_vec` at boundaries.

`Image.from_bytes(path, move data)` detects format from magic (ELF/PE/Mach-O/COFF/DEX/WASM/Java/
IHEX/SREC plus validated GB/NES/SNES/GBA/Genesis ROM/cartridge headers via `rom.blood`, yielding
`BinFormat.Rom`); `engine.load(path)` reads a file
via `std.sys.Fs`. `Image.section_at(addr)` and `Image.read_at(addr, len)` map virtual
addresses to bytes through sections (NWB/NOBITS sections have no file bytes and return `.None`).

## MCP surface

Structured tools only (no raw rizin command passthrough). Current catalog (251 tools) lives in
`packages/blure.mcp/catalog.blood`; handlers in `tools.blood`, `tools_extra.blood`,
`tools_more.blood`, `tools_wave27.blood`, `tools_wave29.blood`, `tools_wave30.blood`,
`tools_wave31.blood`, `tools_wave32.blood`, `tools_wave33.blood`, `tools_wave34.blood`,
`tools_wave35.blood`, `tools_wave36.blood`, `tools_wave37.blood`, `tools_wave38.blood`,
`tools_wave39.blood`, `tools_wave42.blood`, `tools_wave44.blood`, `tools_wave45.blood`,
`tools_wave45b.blood`, `tools_wave46.blood`, `tools_wave47.blood`, `tools_wave48.blood`,
`tools_wave49_tests.blood`, `tools_wave53.blood`, `tools_wave54.blood`, `tools_wave57.blood`,
`tools_wave58.blood`, `tools_wave61.blood`, `tools_live_debug.blood` and `types_tools.blood`.
Group new tools by domain in separate files (`tools/disasm.blood`, `tools/analysis.blood`, ...)
to keep parallel workstreams conflict-free.

| Domain | Tools (status) |
|---|---|
| Session | `open`, `info`, `seek` (done); `close`, `state`, `io_maps` (planned) |
| Metadata | `list_sections`, `list_segments`, `list_symbols`, `list_imports`, `list_exports`, `list_strings`, `list_relocs`, `list_notes`, `list_vtables`, `dwarf_lines`, `dwarf_functions`, `dwarf_aranges`, `dwarf_ranges`, `dwarf_locations`, `dwarf_addr`, `elf_versions`, `elf_symbol_version`, `list_versioned_symbols`, `elf_dynamic`, `elf_gnu_properties`, `elf_relr`, `elf_tls`, `list_rtti`, `list_msvc_rtti`, `list_resources`, `pe_debug`, `pe_exports`, `pe_imports`, `pe_load_config`, `pe_tls`, `pe_delay_imports`, `pe_bound_imports`, `macho_exports`, `macho_fixups`, `macho_binds`, `macho_rebases`, `macho_lazy_binds`, `macho_weak_binds`, `vtable_methods`, `wasm_names`, `wasm_types`, `verify_dex`, `dex_map_list` (done); `list_entries`, `list_classes`, `list_headers` (planned) |
| IL | `lift_instruction` (done; single instruction to ESIL for x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/SPARC/6502/Z80/m68k/AVR/8051/Game Boy/SuperH/MSP430/XAP/i8080/H8/300H/6809/V810/SPC700/6800/65816/RL78/H8/500/MCS-96/OR1K/LoongArch/Xtensa/CHIP-8/i4004/eBPF/Alpha/RX/Propeller/M*CORE/ARC/C166/CR16/EBC/Hexagon/TMS320/TriCore/VAX/XCore/M680X); `emulate`/`eval_esil` (done; `emulate_any` covers the same archs except Dalvik/WASM/X86/V850/S390) |
| Data | `hexdump`, `search_bytes`, `search_strings`, `search_signature`, `search_flirt`, `search_flirt_sig`, `read_bytes`, `inquiry`, `diff_file`, `patch_bytes`, `list_archive` (done; in-memory image only, capped at 4096 bytes); `search_rop` (planned) |
| Disassembly | `disassemble`, `disassemble_dalvik`, `list_functions`, `function_at`, `function_info`, `pseudocode`, `x86_flags` (done); `blocks` (covered by `function_info`) |
| Analysis | `analyze`, `xrefs_to`, `xrefs_from`, `call_graph`, `callers`, `callees`, `reachable_from`, `call_cycles`, `resolve_indirect_calls`, `switch_tables` (multi-arch via `switch_multi.blood`), `stack_frames`, `dataflow`, `list_loops`, `list_noreturn`, `demangle` (done); `rename_function`, `set_type` (planned) |
| Annotations | `add_comment`, `list_comments`, `remove_comment`, `add_flag`, `list_flags`, `remove_flag`, `add_bookmark`, `list_bookmarks`, `remove_bookmark` (done; session-level, works without an open binary) |
| Types | `parse_type`, `list_types`, `apply_type`, `format_type` (done; engine C parser subset, session type store/address associations, C declaration formatter) |
| Config | `get_config`, `set_config`, `save_config`, `load_config` (done; session default sizes/counts plus JSON config file persistence via `engine.Config`) |
| Debug | `debug_open`, `debug_close`, `debug_status`, `debug_add_breakpoint`, `debug_remove_breakpoint`, `debug_list_breakpoints`, `debug_add_thread`, `debug_select_thread`, `debug_set_register`, `debug_get_register`, `debug_read_memory`, `debug_write_memory` (done; pure debug-session model); `live_debug_launch`, `live_debug_attach`, `live_debug_detach`, `live_debug_kill`, `live_debug_status`, `live_debug_continue`, `live_debug_step`, `live_debug_registers`, `live_debug_set_register`, `live_debug_read_memory`, `live_debug_write_memory`, `live_debug_set_breakpoint`, `live_debug_clear_breakpoint` (done; Linux x86-64 ptrace via `blure.debug`); `memory_map`, `backtrace` (planned) |
| Extended | `emulate`, `eval_esil`, `list_abi`, `dex_class_defs`, `elf_symbol_hash`, `list_classes`, `dex_code_info`, `dex_debug_info`, `dex_try`, `dwarf_expr_eval` (done); `decompile` (x86-64/AArch64/ARM/Thumb/MIPS/RISC-V/PPC/SPARC/M68K/WASM/6502/6800/65816/6809/Z80/Game Boy/SuperH/8051/AVR/SPC700/i8080/XCore/ARC/MSP430/V850/H8/300H/XAP/i4004/M680X/
Xtensa/S390/M*CORE/V810/RL78/H8/500/MCS-96/OR1K/LoongArch/CHIP-8/eBPF/Alpha/RX/Propeller/C166/
CR16/EBC/Hexagon/TMS320/TriCore/VAX/x86-32/Dalvik), `search_rop`, `assemble` (x86-64), `assemble_aarch64`, `assemble_riscv`, `assemble_mips`, `assemble_arm`, `assemble_thumb`, `assemble_ppc`, `assemble_sparc`, `assemble_6502`, `assemble_z80`, `assemble_8051`, `assemble_avr`, `assemble_m68k`, `assemble_6809`, `assemble_65816`, `assemble_6800`, `assemble_gb`, `assemble_spc700`, `core_debug_info`, `core_debug_read`, `dex_annotations`, `dotnet_method_bodies`, `plugin_host_load`/`list`/`enable`/`disable`/`remove`/`command`, `save_multi_project`, `load_multi_project`, `pdb_lookup`, `wasm_detail`, `dotnet_tables`, `macho_objc_meta`, `pdb_info`, `pdb_lines`, `parse_ihex`, `parse_srec`, `java_class_info`, `dotnet_info`, `macho_codesign`, `elf_debuglink`, `elf_core`, `basefind`, `write_base64`, `write_duplicate`, `write_increment`, `write_decrement`, `session_db_set`/`get`/`list`/`remove`, `heap_chunks`, `heap_arena`, `register_profile`, `task_create`/`update`/`list`/`cancel`, `rename_function`, `list_renames`, `function_var_add`/`list`/`edit`/`remove`, `plugin_runtime_dispatch_hook`/`invoke`/`state_set`/`state_get`/`state_list`/`state_remove`/`log` (done); `demangle_rust`, `wasm_sections`, `macho_fat`, `list_objc_classes` (done); `dwarf_cfi`, `macho_unwind`, `pe_rich`, `pdb_symbols`, `function_signature` (done); `list_data_xrefs`, `pdb_types`, `search_rop_aarch64`, `search_rop_multi`, `backtrace`, `firmware_hints`, `dex_class_data`, `dwarf_types`, `java_disassemble`, `aarch64_dataflow`, `riscv_dataflow`, `pe_cert`, `open_raw`, `plugin_load`/`plugin_list`/`plugin_show`/`plugin_enable`/`plugin_disable`/`plugin_remove`, `open_rom`, `cil_disassemble`, `ssa`, `calling_convention`, `struct_recover`, `hash_data`, `extract_archive` (done); `list_data_xrefs` covers x86-64 plus multi-arch fallback (done) |
| Project | `save_project`, `load_project` (done; JSON v1 path+seek) |

Conventions:

- Mutating tools are marked with `Tool.Annotations` (readOnlyHint / destructiveHint).
- Structured results use `@derive(std.Json)` DTOs in `tools/*.blood`; text results only for
  display formats such as hexdumps.
- Tool arguments are validated by JSON Schema in the catalog and by `call.decode<T>()` with
  `@std.Json(deny_unknown_fields)`.
- MCP resources (static, JSON): `blure://session/info`, `blure://binary/snapshot`,
  `blure://binary/functions`, `blure://binary/relocs` as read-only views of tool data.
- MCP prompts (static): `triage` (`focus` optional), `explain_function` (`function`
  required), `find_strings` (`query` required); handlers live in `resources.blood` and are
  routed by `dispatch_event` in stdio, HTTP and tests.

## Transports and daemon design

Blood's `mcp` package is a sans-I/O state machine (`Session.feed` / `take_outbound`) and
`mcp.stdio.Runner` is the stdio transport. The same `mcp.Session` should sit behind HTTP
request/response handlers for `--listen`, using `pkg/http` (SSE/Streamable HTTP) — do not fork
protocol logic.

Daemon mode for the TUI serves the same tool dispatcher over JSON-RPC/HTTP. The TUI's backend
trait (once `protocol` exists):

```
Backend:
  open(path) -> Info
  sections() -> [Section]
  disassemble(addr, count) -> [Instruction]
  ...
```

- Local backend: direct calls into `engine`.
- Remote backend: HTTP/JSON-RPC client to `blure-mcp daemon` or a remote MCP endpoint.
- Session isolation: one engine state per connection/session; remote mode must authenticate
  (design item before exposing beyond loopback) and cap request sizes (MCP defaults to 4 MiB).
- Do not bind remote listeners to public interfaces by default; default to `127.0.0.1`.

## TUI design

- `pkg/tui` is a retained-frame, whole-cell toolkit with focus, widgets, `tui.VList` for
  virtualized lists, overlays, and `tui.TestApp` for headless tests. No GTK/Qt/GPU.
- App state in `packages/blure.tui/app.blood`; `main.blood` wires the runtime and host layers.
- Layout target: menu/command bar, left sidebar (file/sections/functions/lists), main pane
  (disassembly/hexdump/graph/decompiler), right or bottom inspector (info/registers/xrefs),
  status bar, and a console overlay. Panes are separate files (`panes/*.blood`) so workstreams
  can add them in parallel after the shell (WS-1.6) defines the pane interface.
- All file-derived text goes through `v.text_untrusted` (terminal hazard sanitization).
- Keyboard: vim-style navigation (`j`/`k`), `Enter` jump, `Tab` cycles panes, `1`–`8` direct
  panes, `q` quit, `:` opens the Blood-native command console. Console grammar (`command.blood`):
  `seek <addr>` (hex `0x…` or decimal; aliases `s`, `goto`), `pane <name>` (`sections`,
  `functions`, `imports`, `exports`, `strings`, `disassembly`, `hexdump`, `xrefs`, `types`,
  `graph`, `annotations`, `pseudo`, `vtables`, `debug`, `plugins`, `dwarf`, `dataflow`,
  `segments`, `relocs`, `resources`, `structs`, `callconv`, `pdb`, `maps`, `threads`, `stack`, `prefs` + short aliases),
  `search [text]` (`find`; filters strings, empty clears), `search bytes <hex>` (byte pattern
  search), `open <path>` (reload local binary), `config set <key> <value>`,
  `method <index|name>` for JVM class disassembly, `pecert` (PE certificate summary), `hash`
  (CRC32/Adler-32/entropy summary), `asm <arch> <instruction>` (assemble one instruction via
  the engine mini assemblers; bytes/size or error in status), `pdb <path>` (PDB C13 lines pane + summary; cap 64 MiB
  file, previews bounded to 64 modules/64 files/128 blocks/256 lines each/512 total lines),
  `pdblines`, `entry`, `help` (`?`),
  `quit` (`q`), `theme <name>`, `keymap <name>`, `dbg launch|attach|detach|kill|cont|step|bp|bpc|regs|setreg|mem ...`.
  The Xrefs pane lists incoming xrefs to `seek`; `Enter` jumps to the source. Runtime themes
  (`engine/theme.blood`: dark/light/solarized/mono) and keymaps (`engine/keymap.blood`:
  default/arrows) drive rendering/keys via `s.config`. The Debug pane (`d` / `:pane debug`)
  shows local live-debug session status/registers/breakpoints via `packages/blure.debug`
  (local x86-64 only; remote mode shows a local-mode-only notice). Maps/Threads/Stack panes
  (`:maps`, `:threads`, `:stack`/`:pane stack`) show bounded procfs maps/threads and backtrace
  frames for debug sessions (local-only for maps/threads; backtrace local/remote). The Dwarf pane (`:pane
  dwarf`/`:dwarf`) renders bounded `.debug_info` types; the Dataflow pane (`:pane
  dataflow`/`:dataflow`) shows per-block register dataflow for x86-64/AArch64/RISC-V. Pseudo
  covers x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/SPARC/M68K/WASM/6502/6800/65816/6809/Z80/
  Game Boy/SuperH/8051/AVR/SPC700/i8080/XCore/ARC/MSP430/V850/H8/300H/XAP/i4004/M680X/Xtensa/
  S390/M*CORE/V810/RL78/H8/500/MCS-96/OR1K/LoongArch/CHIP-8/eBPF/Alpha/RX/Propeller/C166/CR16/
  EBC/Hexagon/TMS320/TriCore/VAX/x86-32/Dalvik; Structs and Callconv panes
  show recovered aggregate layouts and calling conventions; the PDB pane shows bounded C13
  line tables from `:pdb <path>` (local only). Local CLI accepts `--raw <arch>
  [--base ADDR] [--bits N] [--big-endian] FILE` for raw firmware images (all decoded archs,
  incl. Wave 40-43 rl78/h8500/mcs96/or1k/loongarch/xtensa/m65816/m6800/chip8/i4004/ebpf/alpha/rx/
  propeller/mcore/arc/c166/cr16/ebc/hexagon/tms320/tricore/vax). `Esc` cancels,
  Backspace edits. Command semantics are intentionally Blood-native, not rizin-compatible (per
  `docs/DECISIONS.md`).
- Phase 4 UX parity additions (Waves 56-61, checklist in `docs/PHASE4_PARITY.md`):
  panes `Symbols`/`Classes`/`Globals`/`Headers`/`Overview`/`Heap`/`Flirt`/`Basefind`/`SDB`/
  `Processes`/`Regprofile`/`Projects`/`Tasks` (plus earlier panes above), generic `:filter`
  on list panes, write/edit commands (`:write base64|dup|inc|dec`, `:hexdump <addr> [len]`,
  `:editstr`, `:editinsn`, `:rename`/`:unrename`, `:var ...`, `:interval`, `:global`),
  `:proc`/`:attach`, annotation modes (`:annotations`, `:flags`, `:comments`, `:bookmarks`),
  categorized Preferences with extended `Config` prefs, custom theme/keymap editors
  (`:theme edit|reset|list`, `:keymap bind|unbind|reset|list`), layout presets
  (`:layout [name|list|next]` driving sidebar/header/tab rendering), bounded init-file
  overlay (`Dialog.Init`, `:init`), plugin runtime commands (`:plugin runtime ...`),
  project pane/editing (`:projects`, `:project label|seek|comment|notes|switch`,
  `:mapfile`/`:subbin`), and task commands (`:tasks`/`:task ...`).
- Mouse (familiar to Neovim/agent-oriented TUIs): click tabs to switch panes; click a list row
  to select it, click the selected row again (or Enter) to seek/jump; click a disassembly or
  hexdump line to seek there; mouse wheel up/down scrolls the selection or content cursor
  (same semantics as `k`/`j`). Click targets are wired as `tui` widget messages in `draw`;
  wheel events (not click messages) are handled in `on_event`.
- Remote mode replaces direct engine calls with the `Backend` interface; drawing code is
  backend-agnostic.

## Security and trust boundaries

- Binary parsers: bounds-check every offset/length; malformed input returns `.None`/error and
  never traps. Add malformed-input tests for every parser.
- MCP server: treat JSON arguments as untrusted; reject unknown fields; limit result sizes
  (strings limit, hexdump max 4096); no shell-outs based on arguments; MCP stdio runner already
  enforces max line bytes and rejects embedded newlines in outbound frames.
- Path arguments: opening files is the user's request; daemon/remote mode must restrict or
  confirm filesystem access (future auth/allowlist design).
- Debugger: never execute debuggee memory as Blood; ptrace operations are host-privileged and
  must validate pids/addresses.
- Crypto: Blood crypto/TLS packages are unaudited; avoid using them for security-critical paths.

## Testing and CI

- `blood check`, `blood test`, `blood lint`, and `blood build` for both binaries in CI
  (`.github/workflows/ci.yml`).
- Unit tests in sibling `*_tests.blood`; parser tests use synthetic byte arrays plus a few real
  ELF files (`/bin/ls` under `provide { std.sys.Host }`).
- TUI tests are headless via `tui.TestApp` (including `TestApp.resize(cols, rows)` for viewport
  changes). `scripts/verify_tui_pty.py` additionally runs the built binary under a pure PTY with
  no display: sends keys, SGR mouse clicks/wheel, resizes the PTY + `SIGWINCH` (120×40 → 80×24 →
  60×20 → 40×12), checks that frames are emitted and content stays correct, and verifies a clean
  exit (CI runs it).
- MCP tests spawn the built binary (or call the session state machine directly) and send
  newline-delimited JSON-RPC messages; keep a regression script for `initialize` → `tools/list`
  → `tools/call` → `tools/call` (open + hexdump).
