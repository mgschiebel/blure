# Port plan

## Mission

Port Cutter (C++/Qt) and its rizin engine (C) to native Blood, dropping C/C++ dependencies
except the Blood toolchain and Blood packages:

1. Replace the Qt GUI with a terminal UI (`blure-tui`).
2. Add a full MCP interface (`blure-mcp`) with structured tools over both stdio and remote
   transports.
3. `blure-mcp` also acts as the backend services daemon; `blure-tui` can run locally or
   connect to a local/remote backend at runtime.
4. Reach full feature parity with Cutter/rizin over time (static analysis, formats, arches,
   debugger, graphs, decompiler, types, themes, plugins).

Driving decisions made with the user:

- Language: **Blood** (pre-alpha, pinned `0.0.25`).
- Backend: **port rizin natively to Blood** and embed it as the engine (pure native, no FFI to
  the C libraries, from day one).
- TUI: use Blood's native `pkg/tui` (already exists; no notcurses port needed).
- MCP: existing `pkg/mcp` + `pkg/mcp.stdio` + `pkg/jsonrpc`/`pkg/http`; structured tools only
  (no raw command passthrough); stdio and remote transports.
- Binaries: two (`blure-mcp`, `blure-tui`).

## Reality check

- rizin: ~979k lines of C under `librz/` (1.19M with headers elsewhere); `arch/` alone is 429k
  lines of disassembler tables and code.
- Cutter: ~67k lines of C++/Qt across ~170 widgets, ~60 dialogs, preferences, plugins.
- Blood is early pre-alpha with no backward compatibility before 1.0 and a known codegen gap
  (`unsupported generics`, issues #5277 / #7496 and a non-`main` entry variant we reproduced).
- Consequence: "full parity" is a multi-year, multi-contributor effort. The plan below is
  incremental with a working vertical slice first, and uses parallel workstreams to scale.

## What Blood already gives us (do not rebuild)

| Need | Blood package | Notes |
|---|---|---|
| Binary headers | `binfmt` | ELF64, PE32/PE32+, Mach-O 64, `ar`, DWARF line, x86-64 ISA |
| MCP protocol | `mcp`, `mcp.stdio` | Dual-era versions 2025-06-18/2025-11-25/2026-07-28, tools/resources/prompts |
| JSON-RPC / HTTP | `jsonrpc`, `http` | SSE, WebSocket, HTTP/1.1+2 for remote MCP/daemon |
| Terminal UI | `tui`, `terminal`, `ui.tokens` | Retained-frame, focus, `VList`, `TestApp` headless |
| Search/palette | `fuzzy`, `regex` | Command palette, filtered lists |
| Highlighting | `syntax` | Lexers for disassembly/hex/* |
| Graphs | `graph` | Layout data for call graph/CFG; render in TUI canvas |
| Databases | `kv`, `bsqlite`, `sql` | SDB equivalent, project storage |
| Compression/archives | `std.compress`, `lz4`, `xz`, `snappy`, `zip`, `tar`, `brotli` | Firmware/archives/sections |
| Big ints | `uint` | u128/256/512 for emulation/math |
| Scripting | `lua` | Optional plugin scripting (design later) |
| Testing | `verify`, built-in property tests, `TestApp` | Engine invariants, parser fuzzing |
| Effects/services | `std.sys.*` | Testable FS/clock/process via `provide` |

Gaps with no Blood package (must be ported): disassemblers/assemblers and register profiles,
analysis (functions/blocks/xrefs/types/classes), IL/emulation, debugger backends, decompiler,
FLIRT/signatures, magic/inquiry, demanglers, command layer, project format.

## Parity inventory (summary)

Detailed mapping tables live in [`UPSTREAM.md`](UPSTREAM.md).

- **Formats** (`engine/bin`): ELF64 (done, metadata only), ELF32, PE/COFF, Mach-O/fat, DEX, ar,
  raw/firmware, BIOS/ROM; symbols/imports/exports/relocs/entries/version info/notes/debug info.
- **Architectures** (`engine/arch`): x86-64 (first), x86, aarch64, arm, mips, ppc, riscv, wasm,
  6502, others; disassembler + assembler + reg profile + calling conventions + syntax options.
- **Analysis** (`engine/anal`): function discovery (symbols + recursive descent + call refs),
  basic blocks, CFG, xrefs (code/data/string), function vars, switch tables, classes/RTTI,
  vtables, signatures, types, demangling, analysis passes.
- **IL/emulation** (`engine/il`): ESIL-compatible or RzIL-style IR, VM ops, syscall emulation.
- **Data/search** (`engine/search`, `engine/flags`, `engine/io`): strings, bytes, ROP, assembly
  search, flags/spaces, maps, seek, patching, projects.
- **Debugger** (`engine/debug`, `engine/reg`): Linux x86-64 ptrace, breakpoints, step/continue,
  registers, memory, threads, backtrace, maps; gdb remote; more OS/arch later.
- **Cutter UX** (`blure.tui`, `core`): every widget as a TUI pane, dialogs as overlays,
  themes, keymap/shortcuts, layouts, preferences, console/command palette, graphs, decompiler
  view, plugins.
- **MCP** (`blure.mcp`, `protocol`): structured tools for every engine capability, resources,
  prompts, stdio + HTTP/SSE, daemon mode, auth.

## Phases and exit criteria

### Phase 0 — Foundation (current)

Done in this repo:

- Workspace with pinned Blood `0.0.25`, `blood-lint.json`, licensed AGPL-3.0-or-later, NOTICE.
- Contributor docs: README, CONTRIBUTING, CoC, SECURITY, AGENTS.md, docs/{ARCHITECTURE,
  PORT_PLAN, WORKSTREAMS, BLOOD_NOTES, UPSTREAM}.
- CI workflow and issue/PR templates.
- `engine`: ELF64 loader via `binfmt` (sections, segments, symbols, imports/exports, strings,
  entry, arch detection, vaddr reads), hexdump formatting; tests.
- `blure.mcp`: MCP stdio server with 9 structured tools (`open`, `info`, `list_sections`,
  `list_symbols`, `list_imports`, `list_exports`, `list_strings`, `hexdump`, `seek`); tested
  end-to-end.
- `blure.tui`: TUI shell showing info, sections, hexdump; j/k/q handling; headless tests.

### Phase 1 — Static analysis MVP (x86-64 ELF64)

**Status: Wave 1 landed.** All six Wave 1 workstreams are implemented and tested (37 tests):
ELF64 deep metadata, PE/Mach-O loaders, x86-64 decoder, analysis core, MCP tools, and the TUI
pane shell. Remaining Phase 1 polish moves into Wave 2 (broader x86-64 coverage, more tools).

Goal: open a typical Linux ELF64 binary and understand it in both TUI and MCP.

Workstreams (Wave 1, see `docs/workstreams/`):

- WS-1.1 ELF64 deep metadata (relocations, dynamic/versioned symbols, entries, notes, flags).
- WS-1.2 PE/Mach-O loaders via `binfmt`.
- WS-1.3 x86-64 disassembler core (decode, operands, Intel syntax, length).
- WS-1.4 Analysis core (functions, blocks, xrefs).
- WS-1.5 MCP analysis tools (disassemble/functions/xrefs/search/analyze).
- WS-1.6 TUI panes shell (navigation, lists, disasm/hexdump panes, console input).

Exit criteria:

- `blure-mcp` exposes and tests `disassemble`, `list_functions`, `function_info`, `xrefs_to`,
  `search_strings`/`search_bytes`, `analyze_all` on `/bin/ls`.
- `blure-tui` navigates a binary: sections/functions/imports/strings panes, disassembly pane
  with cursor, hexdump pane, console/command bar; headless tests for each pane.
- `blood check`, `blood test`, `blood build` for both binaries in CI.

### Phase 2 — Static parity and breadth

**Status: Waves 2-51 complete** — `packages/protocol`, authenticated TLS HTTP MCP (`/mcp`) +
daemon RPC (`/rpc/*`), `blure-tui --connect`, multi-arch decoders/assemblers/lifters/
decompilers, format loaders/metadata, analysis/IL/C++ types/FLIRT/magic/diff/projects, and TUI
panes/commands. Phase 6 parks optional long-tail depth (see below).

Parallel waves after Wave 1:

- Formats: ELF32, PE details, Mach-O details, DEX, COFF, firmware/raw, archives, DWARF, PDB.
- Architectures: aarch64, arm, mips, ppc, riscv, wasm, x86 (32), 6502, ... each independent.
- Analysis: types/C parser, variables, classes/RTTI/vtables, demangling, signatures/FLIRT,
  switches, strings/xrefs depth, calling-convention recovery.
- IL/emulation, search/ROP, diffing, magic/inquiry, projects/config, flags, layouts.
- TUI: graph/call-graph view, decompiler pane (with a native decompiler subproject), search
  UI, xrefs overlay, themes, preferences, layouts, plugin API.
- MCP: remaining tool domains + resources + prompts; `protocol` package; HTTP/SSE remote MCP;
  daemon mode; TUI `--connect` client.

Exit criteria: feature checklist from `UPSTREAM.md` mostly complete for static analysis;
remote MCP + daemon + TUI remote client work end-to-end with tests.

### Phase 3 — Debugger parity

**Status: Waves 52-55 complete.** Linux x86-64 live ptrace/watchpoints, GDB RSP client/server
and live bridge, core-dump post-mortem debug/backtrace, pure AArch64/macOS/Windows backend
models/facade are implemented; non-Linux live execution remains unverified on Linux hosts.

- Linux x86-64 ptrace backend, then aarch64; gdb remote protocol; macOS/Windows later.
- Engine: reg state, breakpoints (sw/hw), stepping, memory maps, threads, backtrace, heap
  (glibc) analysis.
- TUI debug panes and dialogs; MCP debug tools.
- Exit criteria: debug a simple C program from TUI and via MCP (break, continue, step,
  registers, backtrace, memory read).

### Phase 4 — Full UX parity

**Status: complete (Waves 56-61).** Parity sign-off checklist with tests/equivalents per feature
is in [`PHASE4_PARITY.md`](PHASE4_PARITY.md); wave results are in `WORKSTREAMS.md`.

- Every Cutter widget/dialog listed in `UPSTREAM.md` implemented as TUI pane/overlay or
  equivalent command; graph view; native decompiler; basefind; glibc heap; FLIRT; types
  interactions; write commands; preferences; themes; shortcut customization; multi-binary;
  plugin system.
- Exit criteria: parity checklist sign-off per feature with tests and docs. Delivered: new
  inspection/analysis/process/project/task panes, bounded write/edit commands, extended prefs/
  custom theme/keymap/layout/init editor UX, multi-binary project editing, native plugin runtime
  (hooks/state/log/commands) with TUI/MCP tools, and Phase 4 PTY coverage. Native plugins remain
  Blood-native manifests/built-ins because Blood 0.0.25 has no Lua package.

### Phase 5 — Hardening, performance, releases

- Fuzzing/property tests for parsers and MCP input; benchmarks; packaging (static binaries?
  install docs); release automation; documentation site; migration notes for Cutter users.

### Phase 6 — Optional post-release expansion (parked Phase 2 long tail)

Phase 2 wave plan is complete (Waves 25-51: every dispatched architecture has a decoder, ESIL
lifter/emulation wiring and structured decompiler; ROM/ELF core/PDB/.NET/DEX/WASM detail;
251 MCP tools; full TUI pane/dialog/command set; expanded corpus/fuzz/hardening; Phase 4 UX parity complete in Waves 56-61). Deprioritized
long-tail depth is intentionally parked here for post-release work, not required for 0.6.0:

- **Architecture depth**: expand documented decoder/assembler subsets toward full ISA coverage
  (x86 AVX-512/SSE depth, AArch64 SVE/SME depth, ARM/Thumb-2, MIPS/PPC/RISC-V/SPARC depth,
  embedded/new-arch assemblers and undocumented/exotic forms); additional architectures beyond
  the current rizin set as needed.
- **Format depth**: complete PDB/.NET/DEX/WASM details; full BIOS/raw/archive Image loaders in
  format detection/TUI CLI; deeper PE/Mach-O/ELF metadata edge cases.
- **Analysis depth**: broader switch-table/struct/calling-convention recovery, multi-arch
  dataflow/SSA depth, type inference fidelity.
- **Decompiler fidelity**: convert remaining heuristic decompilers toward higher type/expression/
  semantic fidelity (especially embedded/new archs and WASM), plus output polish.
- **Tooling/UX long tail**: FLIRT/magic/diff/search/config/project/preferences depth, additional
  TUI panes/dialogs/widgets, multi-binary/project UX polish, native plugin runtime/scripting
  API expansion, lifter/emulation coverage for x86-32/Dalvik/WASM/V850/S390.
- **Corpus/performance**: even broader real-binary parity corpus, benchmarks, and parser fuzz
  campaigns beyond the current smoke suite.

## Fanned-out workflow summary

Detailed process in [`WORKSTREAMS.md`](WORKSTREAMS.md).

- Each unit of work is a brief in `docs/workstreams/WS-<wave>.<n>-<slug>.md` with file scope,
  interfaces, acceptance tests, and commands.
- One contributor or opencode subagent session per workstream, on its own branch/worktree.
- Interfaces (`engine/types.blood`, `protocol` DTOs) are frozen at the start of a wave; changes
  go through a documented contract change and an integration checkpoint at the end of the wave.
- Every workstream ends with `blood check`, `blood test`, building both binaries, and a status
  update; the integrator merges and runs the workspace gate.

## Risk register

| Risk | Impact | Mitigation |
|---|---|---|
| Blood is pre-alpha; syntax/std/compiler can change | Rework, broken builds | Pin `0.0.25` in `workspace.blood`; record workarounds in `docs/BLOOD_NOTES.md`; upgrade in dedicated PRs; keep engine code simple |
| Compiler bugs (`unsupported generics` on non-main entries / generic errors) | Blocked work | Entry always `pub fn main`; avoid generic error types in `?`/`catch`; document minimal repros; workaround locally |
| Scale (1.2M LOC engine) | Years of work | Phase vertical slices; parallel workstreams; reuse `binfmt`/`mcp`/`tui`; data-driven arch tables; prioritize x86-64/ELF64 |
| Disassembler table size | Slow progress, correctness | Build decode framework + tests first; generate tables via data/Build scripts; one arch per workstream with encoding test vectors |
| Decompiler parity | rz-ghidra is external C++/Ghidra; huge | Treat as dedicated later phase; design decompiler IR/API after IL exists; TUI pane ready meanwhile |
| Debugger portability | ptrace per-OS/arch | Start Linux x86-64; isolate backend trait; defer other OS |
| License/attribution | Legal risk | AGPL-3.0-or-later repo; NOTICE + UPSTREAM docs; port behavior/reimplement in Blood; no C linking |
| Security of parsing untrusted binaries / remote MCP | Vulnerabilities | Bounds-checked parsers, malformed tests, request caps, localhost default, auth design before remote exposure |
| Contributor coordination | Merge conflicts, drift | Package/file scoping per workstream, frozen interfaces per wave, integration checkpoints, tests and docs required |

## Non-goals (for now)

- Python/C++ plugin compatibility (Cutter's Python bindings and Qt plugins). MCP is the
  automation interface; a Blood/Lua plugin API comes later.
- Qt widgets, styling, SVG icons, HiDPI, translations, updater, bug reporter — GUI concerns
  replaced by TUI.
- Running upstream Cutter/rizin or linking their libraries in any mode.
