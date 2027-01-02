# Upstream mapping and attribution

Local reference checkouts used during planning:

- Cutter: `../cutter` (C++/Qt, 67,205 lines under `src/`)
- rizin: `../cutter/rizin` (C, ~979k lines under `librz/`; 1.19M with headers elsewhere)

Neither tree is a build dependency of this repository. They are behavioral references for the
port. Do not add them as submodules or link their libraries.

## Licenses

| Project | License | Notes |
|---|---|---|
| Cutter | GPL-3.0-or-later (`../cutter/COPYING`) | GUI application |
| rizin | LGPL-3.0-or-later (`../cutter/rizin/COPYING*`) | Engine library and tools |
| Blood | MIT | Toolchain, std, and packages |

blure is AGPL-3.0-or-later. AGPL-3.0 §13 permits combining with GPL-3.0 code, so porting
behavior from Cutter/rizin is compatible. Keep this file and `NOTICE` intact, and do not paste
code from unrelated projects with incompatible licenses.

## rizin modules → port plan

Line counts are `.c` + `.h` under `librz/<dir>` from the local checkout.

| rizin module | LOC | Port destination | Priority | Strategy |
|---|---:|---|---|---|
| `arch/` | 429,148 | `engine/arch/` | P0 (x86-64), P2 (rest) | Architecture framework (decode API, reg profiles, calling conventions, asm syntax). Start x86-64; one file/package per arch; tables as data; test vectors from known encodings. Includes assemblers, ESIL/RzIL arch plugins. |
| `core/` | 161,070 | `engine/cmd/`, `core/` | P0 subset, P2 full | Command interpreter and `cmd_*.c` handlers (`afl`, `pdf`, `px`, `iz`, `s`, `is`, ...). Project/config/tasks/yank/visual mode follow. |
| `bin/` | 126,003 | `engine/bin/` | P0 ELF64, P1 PE/Mach-O, P2 rest | Reuse Blood `binfmt` for headers; add symbols, relocations, dynamic tables, imports/exports, entries, strings, classes, demangling hooks. Formats: ELF32/64, PE/COFF, Mach-O/fat, DEX, ar, firmware/raw. |
| `util/` | 71,185 | Blood std + `engine/util/` | as needed | Bitvectors, SDB→`kv`/`bsqlite`, JSON→`std.json`, buffers, trees, graphs. Only port what std lacks. |
| `include/` | 40,830 | — | — | C headers; replaced by Blood types. |
| `debug/` | 34,472 | `engine/debug/` | P3 | Linux x86-64 ptrace backend first (breakpoints, step/continue, registers, maps, threads, backtrace); then gdb remote protocol, arm64, other OSes. |
| `type/` | 16,387 | `engine/types/` | P2 | C type parser/printer, type matching, variable/arg types. |
| `hash/` | 14,866 | `engine/hash/` | P2 | Checksums/entropy/hash algorithms; note Blood crypto packages are unaudited. |
| `main/` | 12,064 | `blure.mcp`, `blure.tui`, `core/` | P0 shape | CLI entry points, batch mode, task reporting. |
| `io/` | 11,982 | `engine/io/` | P0 (file), P3 (debug) | IO maps, seek, file/debug/malloc backends, patching, permissions. |
| `cons/` | 11,680 | replaced by TUI | — | Terminal/line editing; `pkg/tui` + `pkg/terminal` cover this. |
| `il/` | 11,185 | `engine/il/` | P2 | RzIL/ESIL parsing and emulation. |
| `search/` | 6,212 | `engine/search/` | P1 | Bytes, strings, ROP, assembly search. |
| `crypto/` | 4,714 | `engine/crypto/` | P2 | Classic ciphers/decompression helpers; low priority. |
| `egg/` | 3,954 | `engine/egg/` | P4 | Shellcode assembler (esoteric). |
| `socket/` | 3,555 | replaced by `http`/`jsonrpc` | — | Remote RPC replaced by MCP/HTTP/WS transports. |
| `sign/` | 3,116 | `engine/sign/` | P2 | FLIRT/signature database. |
| `inquiry/` | 2,880 | `engine/inquiry/` | P2 | Binary identification. |
| `magic/` | 2,786 | `engine/magic/` | P2 | Magic file detection. |
| `config/` | 2,682 | `engine/config/`, `core/` | P1 | Config keys, typed values, persistence. |
| `diff/` | 2,353 | `engine/diff/` | P3 | Binary diffing. |
| `reg/` | 2,094 | `engine/reg/` | P1 (profiles), P3 (debug state) | Register profiles, values, arenas. |
| `flag/` | 1,689 | `engine/flags/` | P1 | Flags and flag spaces. |
| `lang/` | 882 | `engine/lang/` | P2 | Language/syntax plugins. |
| `mark/` | 788 | `engine/mark/` | P1 | Marks/bookmarks. |
| `syscall/` | 459 | `engine/syscall/` | P2 | Syscall tables/emulation. |
| `demangler/` | 242 | `engine/demangle/` | P1 | C++/Rust/Swift demangling infrastructure. |

Notes on Blood packages that replace upstream pieces:

- `binfmt`: ELF64, PE32/PE32+, Mach-O 64, `ar`, DWARF line tables, x86-64 ISA scanning.
- `mcp`, `mcp.stdio`, `jsonrpc`, `http`: MCP protocol, stdio and HTTP/SSE/WS transports.
- `tui`, `terminal`, `ui.tokens`, `fuzzy`: terminal UI, widgets, virtualized list, palette.
- `kv`, `bsqlite`, `sql`: SDB-like databases and projects.
- `std.compress` (gzip/deflate/zstd), `lz4`, `xz`, `snappy`, `zip`, `tar`, `brotli`.
- `graph`, `svg`, `mermaid`, `syntax`, `regex`, `uint`, `verify`, `lua`, `pty`, `vt`.

## Cutter features → TUI/MCP parity list

Phase 4 implementation/sign-off mapping for every item below (equivalent pane/command/dialog,
tests and scope notes) lives in [`PHASE4_PARITY.md`](PHASE4_PARITY.md).

Widgets under `../cutter/src/widgets` (each becomes a TUI pane or is folded into one):

Dashboard, Disassembly, DisassemblerGraphView, Hexdump/HexWidget, Decompiler, Functions,
Imports, Exports, Symbols, Strings, Sections, Segments, Classes, Types, Headers, Search, Console,
Registers, Stack, Breakpoints, Threads, Processes, Backtrace, MemoryMap, GlibcHeap (heap dock,
heap bins graph), VTables, Relocs, Resources, SDB, Flirt, Entrypoint, Globals, Flags, Comments,
Overview, Graph/CallGraph, RizinGraphWidget, ListDockWidget/AbstractFilterView, AddressRangeScrollBar.

Dialogs under `../cutter/src/dialogs` (become overlays/prompts/commands):

InitialOptions, NewFile, Xrefs, Comments, Flag, EditString, EditInstruction, EditFunction,
EditMethod, EditVariables, EditRegProfile, RegisterProfile, ProfileDirectives, GlobalVariable,
Breakpoints, RemoteDebug, NativeDebug, AttachProc, MapFile, SubBinarySelector, TypesInteraction,
TypesVariables, HexdumpRange, Mark, Interval, StringList, WriteCommands (base64/duplicate/
increment/decrement), GlibcHeapInfo, GlibcHeapBins, ArenaInfo, basefind tool, LayoutManager,
About, VersionInfo, Welcome, RizinPlugins, RizinTask, AsyncTask, MultitypeFileSave.

Preferences (from `dialogs/preferences`): AsmOptions, AppearanceOptions, GraphOptions,
InitializationFileEditor, DebugOptions, PluginsOptions, AnalysisOptions, ShortcutOptions,
SymbolsOptions, InterfaceOptions, RizinConfigOptions, ColorThemeEdit, Preferences.

Core services (`../cutter/src/core`, `common/`, `plugins/`, `shortcuts/`):

- MainWindow orchestration → TUI app shell and pane manager.
- CutterApplication / Main → `blure-tui` and `blure-mcp` entry points.
- Configuration / TempConfig → `engine.config` + `core` settings.
- RizinWrapper / RizinCpp / CutterJson → `engine` API and `std.json`.
- Sessions / DebugController → session model in `protocol` + `engine.debug`.
- ColorThemeWorker / themes (native, qdarkstyle, midnight, lightstyle) → TUI themes.
- ShortcutManager / DefaultShortcuts → TUI keymap.
- PluginManager (Python + native C++ plugins) → Blood plugin API (design later; `lua` pkg
  available for scripting; no Python/C++ plugin compatibility planned unless explicitly added).
- UpdateWorker, BugReporting, HighDpiPixmap, SvgIconEngine → GUI/platform concerns dropped or
  replaced.
- Python bindings (`src/bindings`, `src/python`) → replaced by MCP as the automation interface;
  a Blood bindings package is out of scope for now.

## Behavioral reference workflow

When porting a command or widget:

1. Find the upstream implementation (`../cutter/src/...`, `../cutter/rizin/librz/...`).
2. Write down its observable contract (inputs, outputs, edge cases) in the workstream brief or
   PR description. Do not copy code verbatim across languages unless license-compatible and
   attributed; prefer reimplementing in idiomatic Blood.
3. Add Blood tests encoding the contract, including malformed/edge inputs.
4. Keep the engine independent of UI and transport.
