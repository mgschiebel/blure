# Handoff — blure (Blood Language Universal Reversing Everything)

Reconnect document for the autonomous porting session. Keep this tracked on `origin/main` so a
fresh session can resume without chat history. This is working handoff material, not release
documentation.

## Current state (2027-01-01, Phase 4 complete, session cleaned up)

- Project: **blure** — native Blood port of Cutter/rizin with engine library, `blure-mcp`
  (stdio + TLS HTTP MCP/daemon), `blure-tui`, `blure-protocol`, and `blure.debug`.
- Origin: `https://github.com/mgschiebel/blure` (branch `main`).
- Waves 25-61 integrated on `main` (post-v0.5.0); Phase 2 static parity waves complete
  (long-tail parked in Phase 6); Phase 3 debugger waves complete; **Phase 4 full UX parity
  Waves 56-61 complete** (`docs/PHASE4_PARITY.md` all DONE). Wave 61 is the latest wave.
- Version: **0.5.0** in all `packages/*/package.blood` manifests and MCP server identity.
  Next release target: **0.6.0** (Phase 5 hardening/release).
- Tags: `v0.1.0`, `v0.2.0`, `v0.3.0` (waves 25-28), `v0.4.0` (waves 29-32), `v0.5.0`
  (waves 33-34). Waves 35-61 are post-v0.5.0 on main.
- Gates passing after Wave 61: `blood check`, `blood lint` (0 findings), `blood test`
  (**4193 tests**), both binaries build, headless PTY scripts `verify_tui_pty.py`,
  `verify_phase4_pty.py` (154 checks), `verify_remote_pty.py` and `verify_gdb_net.py` pass,
  corpus (170 fixtures, 180 checks) + parser fuzz (31 fixtures, 744 mutations) + MCP
  malformed-arg fuzz (251 tools, 1551 calls, server alive/state unchanged) + secret scan
  (1388 files) pass.
- MCP catalog: **251 structured tools** (+ resources/prompts, stdio + TLS HTTP/SSE).
- Latest code commit: `d91ef1d` (`[WS 61.3] Add Phase 4 headless PTY coverage script`);
  Phase 4 sign-off docs follow. `docs/PHASE4_PARITY.md` is the completed parity checklist.
- Session cleanup done: all wave worktrees removed (`git worktree list` clean), all local
  `ws/*` workstream branches deleted, `/tmp/blure-*` / `/tmp/ws*-dist` technical artifacts
  removed, no Herdr wave workspaces or worker agents left running. Only the user's Herdr
  workspaces remain (`wK` is this repo).

### Waves 25-35 landed (newest last; briefs/status in `docs/WORKSTREAMS.md`)

- **Waves 25-26**: 6502/Z80/m68k/AVR/SPARC-adjacent decoders; ROP; PDB/MSF; GDB RSP
  codec/client/transport; syscall tables; glibc heap; x86 assembler; AVX2/BMI; Rust and
  C++ demanglers; Mach-O fat/codesign/ObjC; ELF BE/core/debuglink; Java class; IHEX/SREC;
  basefind; structured decompiler + type recovery; themes/keymaps; live ptrace MCP/TUI debug;
  SSE POST + session isolation; corpus/fuzz CI; .NET metadata; plugin manifest registry.
- **Wave 27**: 6502/Z80/AVX2 dispatch wiring; 12 MCP tools (decompile/assemble/ROP/PDB/IHEX/
  SRecord/Java/dotnet/Mach-O/ELF tools); TUI Debug pane + `:dbg`; big-endian ELF; m68k; WASM
  data/element/global/memory/table; plugin registry model.
- **Wave 28**: loader wiring for BE ELF/Java/IHEX/SREC/m68k; TUI structured decompile pane;
  GDB transport buffer; AArch64 atomics; Mach-O ObjC; typed decompiler locals/expressions;
  Rust legacy+v0 demangler; Mach-O fat parser.
- **Wave 29**: MCP wave 28 integration; `/rpc/debug/*` daemon endpoints + protocol DTOs;
  DWARF CFI parser; Mach-O compact unwind; 6502/Z80 lifters; plugin JSON/file loader; AVR.
- **Wave 30**: AVR dispatch; 6502/Z80 emulation; MCP `dwarf_cfi`/`macho_unwind`; TUI remote
  debug; m68k/AVR lifters; AArch64 decompiler + crypto; PE Rich; corpus 122/480.
- **Wave 31**: AArch64 crypto dispatch; m68k/AVR emulation/lift; arch-aware MCP `decompile`;
  MCP `pe_rich`; TUI AArch64 Pseudo pane; DWARF CFI evaluator + single-frame unwinder;
  RISC-V atomics; function signatures; PDB DBI/CodeView symbols; x86 SSE/AVX assembler depth;
  MCP malformed-argument fuzz.
- **Wave 32**: RISC-V atomics dispatch; MCP `pdb_symbols`/`function_signature`; TUI Plugins
  pane + `:plugin`; multi-frame backtrace walker; x86 data/string xrefs; PDB TPI types;
  AArch64 ROP.
- **Wave 33**: MCP `list_data_xrefs`/`pdb_types`/`search_rop_aarch64`/`backtrace`; TUI
  signatures/data-xrefs mode/`:dbg bt`; AArch64 dataflow; RISC-V decompiler; raw firmware
  builder/hints; EVEX/AVX-512 subset; DEX class_data; SPARC decoder.
- **Wave 34**: SPARC + AVX-512 dispatch; MCP `firmware_hints`/`dex_class_data`; remote
  `/rpc/debug/backtrace` + `/rpc/data_xrefs` + TUI remote wiring; ARM/Thumb, MIPS and WASM
  decompilers; JVM bytecode disassembler; SPARC ESIL lifter; DWARF type DIEs.
- **Wave 35**: MCP arch-aware decompile (ARM/Thumb/MIPS/RISC-V/WASM) + `dwarf_types`,
  `java_disassemble`, `aarch64_dataflow`; TUI multi-arch Pseudo pane (ARM/Thumb/MIPS/RISC-V/
  WASM); AArch64 mini assembler; Intel 8051 decoder; PE certificate table parser; RISC-V
  dataflow; PowerPC decompiler.
- **Wave 36**: 8051 dispatch; MCP `pe_cert`, PPC decompile, `riscv_dataflow`,
  `assemble_aarch64`, plugin management tools, `open_raw` (174 tools); TUI PPC Pseudo, DWARF
  types/Dataflow panes, JVM `:method` disassembly, `:pecert`, `--raw` CLI; SuperH, V850,
  S390, XAP, MSP430, Game Boy decoders; RISC-V/MIPS mini assemblers; ROM/cartridge header
  parser; .NET CIL disassembler; multi-arch data xrefs; x86-64 decompiler expression/type/
  call/switch quality; SSA IR module.
- **Wave 37**: dispatch for SH/V850/S390/XAP/MSP430/Game Boy; MCP `open_rom`,
  `cil_disassemble`, `ssa`, `assemble_riscv`/`assemble_mips`, multi-arch `list_data_xrefs`
  (179 tools); TUI Segments/Relocs/Resources panes, `:open`, `:search bytes`, `:config set`;
  ARM/Thumb, PPC and SPARC mini assemblers; calling-convention and struct recovery;
  hashes/entropy; ar/stored-ZIP extraction; AArch64/RISC-V decompiler quality; SPARC
  decompiler; multi-arch ROP; x86 SSE-group and AArch64 SVE decoder modules (dispatch in
  Wave 38).
- **Wave 38**: x86 SSE-group/AArch64 SVE dispatch; MCP `calling_convention`, `struct_recover`,
  `hash_data`, `extract_archive`, `search_rop_multi`, ARM/Thumb/PPC/SPARC assemblers, SPARC
  decompile, `open_raw` extensions (188 tools); TUI SPARC Pseudo, Structs/Callconv panes,
  `:hash`; i8080, H8/300H, 6809, V810, SPC700 decoders; 6502/Z80 mini assemblers; PDB C13
  lines; C type parser depth; ARM/MIPS/PPC decompiler quality; M68K decompiler module.
- **Wave 39**: dispatch for i8080/H8/300H/6809/V810/SPC700; MCP `pdb_lines`,
  `assemble_6502`/`assemble_z80`, M68K decompile dispatch, `open_raw` new arch names (191
  tools); TUI M68K Pseudo, `:pdb` summary, `--raw` new arch names; RL78, H8/500, MCS-96,
  OpenRISC 1000, LoongArch, Xtensa, WDC 65816, Motorola 6800 decoders; 8051/Game Boy/SuperH/
  MSP430/XAP ESIL lifter modules.
- **Wave 40**: dispatch for RL78/H8/500/MCS-96/OR1K/LoongArch/Xtensa/65816/6800; SPARC/8051/
  Game Boy/SuperH/MSP430/XAP lifters wired into `emulate_any`; ESIL lifters for i8080, H8/300H,
  6809, V810, SPC700, 6800, 65816, RL78, H8/500, MCS-96, OR1K, LoongArch, Xtensa; all 13 new
  archs wired into `emulate_any`; MCP `lift_instruction` covers every lifted arch and `open_raw`
  accepts all new arch names (191 tools); TUI `--raw` new arch names and bounded PDB lines pane
  (`:pdb`/`:pdblines`/`:pane pdb`); lint cleanup for 40.3 lift helpers.
- **Wave 41**: Phase 2 breadth batch E: CHIP-8/SCHIP, Intel 4004, eBPF (LE+BE), DEC Alpha,
  Renesas RX, Parallax Propeller P1, Motorola M*CORE decoders; 8051, AVR and M68K mini
  assemblers; multi-architecture switch-table recovery (`switch_multi.blood`);
  GB/NES/SNES/GBA/Genesis ROM detection in `Image.from_bytes` with `BinFormat.Rom` and magic
  inquiry.
- **Wave 42**: dispatch + lifters + `emulate_any` for CHIP-8/i4004/eBPF/Alpha/RX/Propeller/
  M*CORE; decoders for ARC, C166/XC16x, CR16, EBC, Hexagon, TMS320C54x, TriCore, VAX; fixed
  AVR `ldd`/`std` Y-pointer mask; MCP `assemble_8051`/`assemble_avr`/`assemble_m68k` (194
  tools), `lift_instruction`/`open_raw` new archs, multi-arch `switch_tables`; TUI `--raw` new
  arch names and `:asm` console assembler.
- **Wave 43**: dispatch + lifters + `emulate_any` + MCP lift/open_raw for ARC/C166/CR16/EBC/
  Hexagon/TMS320/TriCore/VAX; decoders for XMOS XCore and Motorola M680X (68HC11/CPU12);
  Phase 3 start: ELF core-dump debugger loader (`core_debug.blood`), sans-I/O GDB remote debug
  session driver (`gdb_debug.blood`), TUI Maps/Threads/Stack debug panes and Wave 43 `--raw`
  arch names.
- **Wave 44**: dispatch + lifters + `emulate_any` + MCP lift/open_raw for XCore/M680X; mini
  assemblers for 6809/65816/6800 (MCP tools too); TUI Preferences pane, `--raw` xcore/m680x,
  `:asm` 6809/65816/6800; native capability-scoped plugin host (`plugin_host.blood`); WASM
  decompiler expression/call quality pass; MCP `core_debug_info`/`core_debug_read` tools.
- **Wave 45**: structured decompilers for 6502/6800/65816, 6809, Z80, Game Boy (MCP + TUI
  Pseudo dispatch); Game Boy & SPC700 mini assemblers (MCP `assemble_gb`/`assemble_spc700` +
  TUI `:asm`); DEX annotation set/item parser (`dex_annotations.blood`, MCP `dex_annotations`);
  .NET method body/exception parser (`dotnet_body.blood`, MCP `dotnet_method_bodies`);
  multi-binary project model (`project_multi.blood`); TUI Help/Welcome/About overlays; MCP
  plugin host load/list/command tools.
- **Wave 46**: structured decompilers for SuperH/8051/AVR/SPC700/i8080 (MCP + TUI Pseudo);
  PDB DBI/module/section-contribution detail (`pdb_detail.blood`); unified WASM module detail/
  validation/name resolution (`wasm_detail.blood`); TUI `:project` multi-binary commands; MCP
  `save_multi_project`/`load_multi_project` + plugin host enable/disable/remove tools.
- **Wave 47**: structured decompilers for XCore/ARC/MSP430/V850/H8/300H (MCP + TUI Pseudo);
  full .NET metadata table parser (`dotnet_tables.blood`); PDB address lookup/aggregate summary
  (`pdb_lookup.blood`); TUI plugin host console commands; MCP `pdb_lookup`, `wasm_detail`,
  `dotnet_tables` tools.
- **Wave 48**: structured decompilers for XAP/i4004/M680X/Xtensa/S390/M*CORE (MCP + TUI
  Pseudo); Mach-O ObjC categories/protocols/properties/ivars parser (`macho_objc_extra.blood`);
  MCP `macho_objc_meta` tool (216 tools).
- **Wave 49**: structured decompilers for V810/RL78/H8/500/MCS-96/OR1K/LoongArch/CHIP-8/eBPF/
  Alpha/RX (MCP + TUI Pseudo); MCP tool count stays 216.
- **Wave 50**: structured decompilers for Propeller/C166/CR16/EBC/Hexagon/TMS320/TriCore/VAX/
  x86-32/Dalvik (MCP + TUI Pseudo). Every dispatched engine architecture now has a structured
  decompiler (216 tools).
- **Wave 51**: multi-arch data xref extension to Wave 40-50 archs; corpus expanded to 170
  fixtures/180 checks and parser fuzz to 31 fixtures/744 mutations; Wave 40-50 malformed-input
  hardening test sweeps; TUI diagnostics commands (`:dex`, `:dotnet`, `:wasm`, `:pdblookup`).
- **Wave 52 (Phase 3)**: AArch64 Linux debug backend pure model/regset/DBGWCR helpers;
  sans-I/O GDB RSP server state machine (`gdb_server.blood`); watchpoint model + x86-64
  debug-register encoding (`blure.debug/watchpoint.blood`); TUI `--core` post-mortem
  integration in Debug/Maps/Threads/Stack panes; core-dump DWARF CFI backtrace walker
  (`core_backtrace.blood`).
- **Wave 53 (Phase 3)**: live x86-64 ptrace hardware watchpoints (`ptrace_watch.blood`);
  pure `DebugSession` watchpoint model/hit checks; GDB RSP server backend adapter over core
  dumps/sessions (`gdb_backend.blood`); bounded GDB RSP network bridge in `blure-mcp`
  (`--gdb-listen`, `gdb_net.blood`, `scripts/verify_gdb_net.py`); MCP `core_backtrace` tool;
  TUI core CFI backtrace/selected-thread registers in Debug/Stack panes.
- **Wave 54 (Phase 3)**: AArch64 Linux ptrace host bindings (`aarch64_ptrace.blood`); MCP live
  + session watchpoint tools (`live_debug_*watchpoint`, `debug_*watchpoint`; 223 tools); TUI
  `:dbg watch` commands + Debug pane watchpoint display; pure macOS/Darwin and Windows x64
  debug models (`macos_debug.blood`, `windows_debug.blood`); daemon `/rpc/debug/*watchpoint*`
  endpoints. Live AArch64/macOS/Windows execution remains unverified on this Linux x86-64 host.
- **Wave 55 (Phase 3 polish)**: TUI remote watchpoint RPC wiring + remote PTY checks; live
  ptrace backend for GDB RSP bridge (`gdb_live_backend.blood`); cross-platform debug backend
  facade (`blure.debug/backend.blood`); core-debug/backtrace mappings for ARM/Thumb/RISC-V/
  MIPS/PowerPC; DebugSession watchpoint hit events/stop reporting.

### Phase 4 waves 56-61 landed (full UX parity; see `docs/PHASE4_PARITY.md`)

- **Wave 56 (Phase 4 foundations)**: engine `write_ops` (base64/duplicate/inc/dec in-memory),
  `session_db` (bounded SDB key/value + strict JSON/file), `heap_arena` (glibc64 arena/bins),
  `reg_profile` (built-in profiles + directive parser) and `task_model`; TUI Symbols/Classes/
  Globals/Headers/Overview panes + generic list `:filter`.
- **Wave 57 (analysis tools + MCP pack 1)**: engine `function_vars` (function vars + name
  override map); MCP 15 tools: `write_*`, `session_db_*`, `heap_chunks`/`heap_arena`,
  `register_profile`, `task_*` (238 tools); TUI Heap/Flirt/Basefind/SDB panes + `:write`
  commands + `:hexdump <addr> [len]`.
- **Wave 58 (dialogs/processes + MCP pack 2)**: engine `proc_list` (procfs parsers + bounded
  host listing); MCP rename/function-var tools (`rename_function`, `list_renames`,
  `function_var_*`, 244 tools); TUI Processes/Regprofile panes, annotation modes
  (`:annotations`/`:flags`/`:comments`/`:bookmarks`), `:rename`/`:unrename`, `:var ...`,
  `:editstr`, `:editinsn`, `:interval`, `:global`, `:newfile`, `:version` and `:attach`.
- **Wave 59 (preferences/themes/keymaps/layouts)**: extended optional `Config` prefs
  (asm/appearance/graph/debug/plugins/analysis/symbols/interface/init/custom JSON) with
  helpers/validation; custom theme color/JSON helpers; custom keymap bind/JSON helpers;
  `layout` presets (wide/tall/compact/focus); TUI categorized prefs, rendered prefs/layout
  application, `:theme edit|reset|list`, `:keymap bind|unbind|reset|list`, `:layout`,
  `Dialog.Init` + `:init` bounded viewer/editor and persistence.
- **Wave 60 (plugin runtime/project/init models)**: engine `plugin_runtime` (hook dispatch with
  capability checks, plugin state CRUD, bounded audit log, expanded pure built-in commands);
  multi-project UX helpers (labels/seek/comments/notes/arch/base/active); `init_file`
  parse/join/validate model.
- **Wave 61 (Phase 4 finish + sign-off)**: TUI plugin runtime commands/state/log, Projects pane
  + project editing/mapfile/subbin, Tasks pane + `:task` commands; MCP plugin runtime tools (7
  new => 251 tools); headless `scripts/verify_phase4_pty.py` (154 checks) wired into CI;
  `docs/PHASE4_PARITY.md` sign-off + architecture/README/PORT_PLAN/WORKSTREAMS updates.

Earlier waves 1-24 are summarized in `docs/WORKSTREAMS.md` and git history (starting from the
Wave 1 static-analysis MVP through multi-arch/format breadth, remote TLS MCP/daemon, TUI panes,
project/config/annotations, debug package).

## User working preferences / standing instructions

- Respond/commit in **waves**: one workstream per commit; integrate all workers' commits onto
  `main` and push to `origin/main`.
- **Continue autonomously** without routine check-ins; user explicitly asked to continue until
  the port is complete or human input is genuinely needed.
- Keep `handoff.md` updated (current commit, gate/test/tool counts, remaining work) and pushed.
- Stay on `0.x.y` semver while pre-1.0. **1.0.0 is blocked** until Blood reaches GA and
  TLS/crypto is GA/audited (see `docs/DECISIONS.md`).
- Use Herdr worktrees + parallel opencode sessions to maximize parallelism for new/isolated
  work, then integrate serially.
- Run the full gate before reporting done; never weaken/delete tests; never commit binaries,
  secrets, keys, certificates or tokens; run `python3 scripts/check_secrets.py`.
- Native Blood only (no C/C++ FFI to Cutter/rizin). TUI/MCP input and binaries are untrusted;
  bounds-check parsers and cap sizes; malformed-input tests required for parsers.

## Environment

- Working directory: `/home/mike/projects/blood-cutter`; repo/package/binary names `blure`.
- Blood `0.0.25` pinned in `workspace.blood`; `export PATH="$HOME/.blood/bin:$PATH"` before
  Blood commands (already on PATH in this environment).
- Linux x86-64 host (Omarchy). Do not resize the user's real terminal; use headless PTY
  scripts. Cached Blood packages live under `~/.cache/blood/v1/pkgs/<hash>` (source readable).
- Git identity configured; `origin` pushes work. `dist/` is gitignored.
- Herdr session: current workspace `wK`; do not touch other user workspaces (`wJ` etc.).
- `pkg/lua` is **not available** in pinned Blood 0.0.25 (`blood show --all lua` fails); plugin
  runtime must remain Blood-native until toolchain upgrade.

## Gate (run before each wave commit)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood lint
blood test
mkdir -p dist
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui

python3 tests/generate_corpus.py /tmp/blure-corpus
python3 tests/corpus_check.py --mcp dist/blure-mcp --fixtures /tmp/blure-corpus
python3 tests/fuzz_parsers.py --mcp dist/blure-mcp --fixtures /tmp/blure-corpus
python3 tests/fuzz_mcp_args.py --mcp dist/blure-mcp

python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls
python3 scripts/verify_remote_pty.py dist /bin/ls
python3 scripts/verify_gdb_net.py dist /bin/ls
python3 scripts/check_secrets.py
```

`blood pkg lock` only if package deps/grants changed (run sequentially; can report "package
changed during operation" if parallel edits — rerun). Lint advice exits 0 but keep 0 findings.
Remove `/tmp/blure-corpus*` and test binaries when wiring down a session.

## Parallel Herdr wave workflow

1. Write self-contained briefs in `docs/workstreams/WS-<wave>.<n>-<slug>.md` (file scope, APIs,
   tests, commands, out-of-scope) and commit them before creating worktrees.
2. Create one worktree per independent workstream, then start an opencode agent in its root
   pane and prompt it (agents commit on their `ws/<id>` branch and do **not** push):
   ```sh
   herdr worktree create --cwd /home/mike/projects/blood-cutter \
     --branch ws/<id> --base main --path /home/mike/projects/blure-ws<id> \
     --label "<label>" --no-focus
   herdr agent start wsNNN --kind opencode --pane <pane-id> -- --auto
   herdr agent prompt wsNNN "... read AGENTS.md, docs/BLOOD_NOTES.md, docs/ARCHITECTURE.md,
     docs/workstreams/<BRIEF>.md ... commit '[WS N.M] ...' ..."
   ```
3. **Avoid file conflicts**: only one worker per wave may edit shared files (`engine` dispatch/
   types, `blure.mcp/catalog.blood` + `tools*.blood`, `blure.tui/app.blood` + tests, `protocol`,
   `http_server.blood`, `scripts/verify_remote_pty.py`). New engine module files are safe in
   parallel. Workers must stay in file scope and run `blood check`/relevant tests/builds.
4. Monitor with `herdr agent list` / `herdr agent read <name>`; when a worker reports done, check
   its commit with `git -C ... log`, cherry-pick onto `main`, run targeted tests, remove its
   worktree immediately (`herdr worktree remove --workspace <wsid> --force`).
5. After all wave commits: full gate, update docs (`docs/WORKSTREAMS.md` status table,
   `docs/ARCHITECTURE.md` tool/package counts, `README.md`, `handoff.md`), commit/push. For a
   release: bump all 5 `package.blood` versions + MCP identity in `main.blood`/`http_server.blood`,
   add `docs/RELEASES.md` highlights, tag `vX.Y.0`, push main + tag.
6. If a worker stalls/ends without creating files (e.g. cut off mid-exploration), re-prompt the
   same agent with explicit files/next steps; never rerun uncertain work blindly.
7. At session end: remove remaining worktrees, delete local `ws/*` branches (all content is
   cherry-picked), clean `/tmp` artifacts, ensure `git status`/`git worktree list` clean, update
   `handoff.md`, push.

## Packages / current implementation (summary)

- `packages/engine`: formats ELF64/ELF32 (LE+BE), PE32+ (detail/resources/debug/TLS/load config/
  delay+bound imports/Rich/certs/.NET metadata), Mach-O thin/fat/codesign/ObjC/unwind, COFF,
  DEX (header/map/class defs/class data/try/debug/values/annotations), WASM (module/types/names/
  data/elements/globals/memory/table/code/decompile), Java class + JVM bytecode, Intel HEX/
  S-record, ROM/cartridge headers (GB/NES/SNES/GBA/Genesis), raw firmware hints, archive
  metadata + ar/stored-ZIP extraction; decoders x86-64 (integer/SSE/AVX/AVX2/BMI/x87/EVEX/
  SSE-group subset, mini assembler), AArch64 (int/FP/SIMD/mem/system/atomics/crypto/SVE
  subset/lift, mini assembler), ARM/Thumb(-2, mini assembler), MIPS (LE+BE, mini assembler),
  PPC (LE+BE, mini assembler), RISC-V (32/64 + RVC + atomics, mini assembler), SPARC (mini
  assembler), 6502/Z80 (mini assemblers), m68k, AVR, 8051, SH, V850, S390, XAP, MSP430, Game
  Boy, i8080, H8/300H, 6809, V810, SPC700, RL78, H8/500, MCS-96, OpenRISC 1000, LoongArch,
  Xtensa, WDC 65816, 6800, Dalvik, WASM; ESIL VM + lifters/emulation for x86-64/AArch64/ARM/
  Thumb/MIPS/PPC/RISC-V/6502/Z80/m68k/AVR/SPARC/8051/Game Boy/SuperH/MSP430/XAP/i8080/H8/300H/
  6809/V810/SPC700/6800/65816/RL78/H8/500/MCS-96/OR1K/LoongArch/Xtensa (`emulate_any`); analysis
  (functions/blocks/xrefs/callgraph/CFG/dataflow x86+AArch64+RISC-V/
  SSA IR/stackvars/switch/ABI/noreturn/signatures/types calling-convention+struct recovery/
  data xrefs multi-arch/RTTI/classes/vtables/FLIRT/magic/diff/ROP/multi-arch ROP/heap/
  basefind/hashes/entropy; Phase 4: `write_ops`, `session_db`, `heap_arena`, `reg_profile`,
  `task_model`, `function_vars`, `proc_list`, `layout`, `plugin_runtime`, `init_file`, extended
  config/theme/keymap/project_multi models); decompilers (x86-64, AArch64, ARM/Thumb, MIPS, RISC-V, PPC, SPARC,
  M68K, WASM) with CFG structuring/types/expressions and x86/AArch64/ARM/MIPS/PPC/RISC-V
  quality passes; DWARF line/info/ranges/loclists/expr/lookup/str/CFI/unwind/backtrace/types;
  PDB/MSF info/DBI/symbols/TPI types/C13 lines; GDB RSP codec/client/transport; syscalls;
  plugins manifest/JSON/registry; config/project v3 annotations/types/persistence.
- `packages/protocol`: Snapshot/Instruction/Function/Xref/Project DTOs, SSE framing, debug RPC
  DTOs (`debug.blood`), analysis DTOs (`analysis.blood`).
- `packages/blure.mcp`: 251 tools across `catalog.blood`/`tools*.blood` (see catalog; Wave 57/58/61
  added write/session-db/heap/register/task, rename/function-var and plugin-runtime tools), MCP
  resources/prompts, stdio + TLS HTTP `/mcp` (JSON + one-shot SSE, sessions isolated/capped 64)
  + `/rpc/*` (snapshot/disasm/read/functions/xrefs/data_xrefs + live `/rpc/debug/*` incl.
  backtrace), bearer auth.
- `packages/blure.tui`: panes Sections/Functions/Imports/Exports/Strings/Disassembly/Hexdump/
  Xrefs(code/data)/Types/Graph(CFG/call)/Annotations/Pseudo(structured x86-64/AArch64/ARM/Thumb/
  MIPS/PPC/RISC-V/SPARC/M68K/WASM + flat)/Vtables/Debug/Plugins/Dwarf/Dataflow/Segments/Relocs/
  Resources/Structs/Callconv/Pdb; Phase 4 adds Symbols/Classes/Globals/Headers/Overview/Heap/
  Flirt/Basefind/SDB/Processes/Regprofile/Projects/Tasks panes, `:filter`, write/edit/var/rename
  commands, annotation modes, categorized prefs/layouts/custom themes/keymaps, `Dialog.Init`
  `:init` editor, plugin runtime `:plugin runtime ...`, project editing (`:projects`, `:project
  label|seek|comment|notes|switch`, `:mapfile`/`:subbin`) and `:task` commands; themes/keymaps/
  layout runtime; console commands (`:method`, `:pecert`, `:hash`, `:pdb`, `:pdblines`, `:open`,
  `:search bytes`, `:config set`, `:plugin ...`, `:dbg ...`); live local ptrace + remote
  `/rpc/debug/*` debug; remote `--connect`; `--raw` CLI for raw firmware.
- `packages/blure.debug`: Linux x86-64 ptrace backend/launch/procfs + pure AArch64 primitives.

## Known limitations / remaining work

- **Integration backlog**: waves 36-40 finished the MCP/TUI backlog; Wave 61 leaves only
  long-lived SSE/streaming blocked on the http package lacking a streaming response API.
- **Lifter/emulation gaps**: all decoded architectures now have ESIL lifters and
  `lift_instruction`/`emulate_any` dispatch apart from `.X86` (32-bit), `.Dalvik`, `.Wasm`,
  `.V850`, `.S390` (unsupported in `emulate_any`/lift); lifters remain documented subsets
  of each decoder's ISA (see each module header for approximations/known gaps).
- **Phase 2 static parity**: wave plan complete (Waves 25-51; all dispatched archs have
  decoders/lifters/emulation/structured decompilers; ROM/core/PDB/.NET/DEX/WASM detail; corpus
  170 fixtures/180 checks, fuzz 744 mutations). Long-tail depth is **parked as Phase 6
  post-release expansion** in `docs/PORT_PLAN.md` / `docs/WORKSTREAMS.md`: full decoder/
  assembler ISA subsets, complete PDB/.NET/DEX/WASM and BIOS/raw/archive loaders, analysis/
  decompiler fidelity, extra corpus/benchmarks.
- **Phase 3 debugger**: Linux x86-64 ptrace/watchpoints, GDB RSP client/server/live bridge,
  core-dump post-mortem debug/backtrace and pure AArch64/macOS/Windows models/facade are
  implemented; non-Linux live execution remains unverified on Linux x86-64 hosts.
- **Phase 4 UX/plugins**: Waves 56-61 complete (`docs/PHASE4_PARITY.md` all DONE). Known scope
  notes: native plugins are Blood-native manifests/built-ins (no Lua in Blood 0.0.25);
  `:mapfile`/`:subbin` are project-backed metadata aliases (no fake IO map claim); `:init`
  edits/saves init files but does not execute them at startup; write/edit commands patch the
  in-memory image only; `asm_syntax` stores/validates `att` but rendering remains Intel.
- **Phase 5 hardening/release (next)**: full parity corpus/benchmarks/docs site, packaging,
  security review, migration notes; 1.0.0 remains blocked on Blood GA + audited/GA TLS. Next
  release target **0.6.0**.

## Suggested next wave order

1. Phase 5 hardening/release: parity corpus/benchmarks/docs site, packaging/releases, security
   review; prepare the 0.6.0 release (bump manifests/MCP identity, release notes, tag).
2. Phase 6 (optional post-release): parked Phase 2 long-tail expansion per `docs/PORT_PLAN.md`.
   Phase 3 live non-Linux host call layers also remain unverified/parked if native execution
   on macOS/Windows is required.
3. Optional follow-ups: init-file startup execution, long-lived MCP SSE/streaming when the
   http package gains a streaming response API.

## Blood 0.0.25 notes / gotchas

- `if let` rejected: use `if expr is .Some(x) { ... }`; `let` mutable; no semicolons; return type
  before `needs`/`fails`.
- `?` only in compatible return/failure types; wrap `(u32_le(...) ?? 0).to_u64()` carefully.
- `priv` items are package-internal across files in same namespace (e.g. helpers reused across
  engine modules); `blood show --all <Symbol>` / cached package sources are useful.
- `@derive(Copy)` rejected/advised on structs >64 bytes or containing `str`; use `@derive(Eq,Show)`
  and `.clone()`; `blood lint` advice exits 0 but keep 0 findings.
- Adding fields to `Server`/`UiState` requires updating all struct literals/tests; adding `Arch`
  variants requires updating exhaustive matches across workspace.
- Dependencies on FFI packages (e.g. `blure.debug` from `blure.mcp`/`blure.tui`): add `ffi: Ffi {}`
  to consumer package and `Dep { name: "blure.debug", allow_ffi: true }`; `workspace.blood`
  grants not needed for that pattern.
- `std.json` enum field names default to variant names (`OnOpen`, `ReadImage`) unless
  `rename_all`/attrs; JSON DTOs use `@derive(std.Json)`/`deny_unknown_fields`.
- `std.sys.Fs.write/read_regular_bounded` patterns used for bounded file I/O; tests touching FS
  use `provide { std.sys.Host }`.
- `blood pkg lock` can report changed-during-operation if edits run concurrently; rerun sequentially.
- Tests/corpus are deterministic; regenerate corpus after format detection changes (e.g. BE ELF
  made the old `elf32_bad` fixture valid, so it now corrupts EI_CLASS instead).
- Herdr agents: `herdr agent prompt <name> "..."` without `--wait` submits immediately; poll
  `herdr agent list`/`read`; remove worktree when integrated; clean `ws/*` branches at session end
  (cherry-picked commits are not ancestors so `--merged` reports none).

## Reconnect protocol

1. Read this file, `docs/DECISIONS.md`, `docs/WORKSTREAMS.md` (wave table + statuses),
   `docs/ARCHITECTURE.md`, and `docs/BLOOD_NOTES.md`; check `git status`/`git log --oneline -5`.
2. Run the full gate above to confirm baseline (4193 tests / 251 tools / 170 fixtures /
   744 fuzz mutations / 154 Phase 4 PTY checks expected; secret scan includes the new script).
3. Pick next wave from "Suggested next wave order" (Phase 4 is complete; start Phase 5); write
   briefs, launch parallel Herdr workers for independent files, cherry-pick completed branches,
   run full gate, update docs/handoff, commit/push `main`.
4. Repeat without pausing unless blocked or user says stop; clean up worktrees/temp/local branches
   and update this file at session end.
