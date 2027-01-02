# blure

**Blood Language Universal Reversing Everything** — Cutter, ported to the
[Blood](https://blood-lang.org) language.

A terminal-first reverse-engineering platform: a native Blood analysis engine, a full-featured
MCP server (`blure-mcp`), and a TUI (`blure-tui`) that runs against the engine in-process or
connects to a local/remote `blure-mcp` daemon.

This is an independent port of [Cutter](https://github.com/rizinorg/cutter) (C++/Qt) and its
[rizin](https://github.com/rizinorg/rizin) engine, with the Qt GUI replaced by a terminal UI and
a structured Model Context Protocol interface added. See [`docs/PORT_PLAN.md`](docs/PORT_PLAN.md)
for the full scope, phases, and workstreams.

> **Status: pre-alpha foundation (v0.5.0 + post-release waves).** Blood itself is pre-alpha and pinned to
> `0.0.25`. The repo currently ships ELF64/ELF32 (LE+BE)/PE/Mach-O (thin/fat)/COFF/DEX/WASM/Java-class/
> Intel-HEX/S-record/ROM-cartridge-header loaders, x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/6502/Z80/
> m68k/8051/SuperH/V850/S390/XAP/MSP430/Game Boy/i8080/H8/300H/6809/V810/SPC700/RL78/H8/500/MCS-96/
> OpenRISC/LoongArch/Xtensa/65816/6800/CHIP-8/i4004/eBPF/Alpha/RX/Propeller/M*CORE/ARC/C166/CR16/
> EBC/Hexagon/TMS320/TriCore/VAX/XCore/M680X + JVM + .NET CIL decoders with ESIL lifters for
> dispatched archs and `emulate_any` straight-line emulation,
> x86-64/AArch64/RISC-V/MIPS/ARM/Thumb/PPC/SPARC/6502/Z80 mini assemblers, SSA IR and multi-arch data
> xrefs, a static analysis/decompiler foundation, an MCP stdio/remote server with 251 structured tools,
> resources and prompts, and a multi-pane TUI with themes, keymaps, layouts, preferences,
> decompiler, DWARF-type/dataflow/metadata/struct/callconv, analysis-tool (Heap/Flirt/Basefind/SDB),
> process/task/plugin-runtime and live-debug panes. Phase 4 full UX parity is complete (see
> `docs/PHASE4_PARITY.md`); Phase 5 hardening/release is next. The rest is planned in `docs/`.

## What works today

- `packages/engine` — binary image model; ELF64/ELF32 (sections, segments, symbols,
  imports/exports, strings, relocations, dynamic libraries, interpreter, soname, versioning,
  RELR, TLS, GNU properties, notes, build-id, debuglink; big-endian support), PE32+ (sections,
  imports, exports, resources, debug/PDB, TLS, load-config, delay/bound imports, base relocs,
  .NET/CLR metadata), Mach-O 64 (thin + fat slices, segments, sections, symbols, dylibs, bind/
  rebase/lazy-weak, chained fixups, export trie, code signature, Objective-C metadata), COFF,
  DEX (header/checksum, map, class defs, code/try/debug/values/annotations), WASM (types/names/
  data/elements/globals/memories/tables, bytecode), Java `.class` + JVM bytecode, Intel HEX,
  S-record and Game Boy/NES/SNES/GBA/Genesis ROM-header loaders; x86-64 decoder (integer/SSE/
  AVX/AVX2/BMI/x87 and assembler), AArch64 decoder (integer/FP/SIMD/memory/atomics/crypto),
  ARM/Thumb (16-bit + Thumb-2, mini assembler), RISC-V (32/64 + RVC + atomics, mini
  assembler), MIPS/PPC (LE+BE, mini assemblers), SPARC (mini assembler), 6502, Z80, m68k,
  8051, SuperH, V850, S390, XAP, MSP430, Game Boy LR35902, Intel 8080, H8/300H, 6809, V810,
  SPC700, RL78, H8/500, MCS-96, OpenRISC 1000, LoongArch, Xtensa, WDC 65816, Motorola 6800,
  CHIP-8/SCHIP, Intel 4004, eBPF, DEC Alpha, Renesas RX, Parallax Propeller, Motorola M*CORE,
  Synopsys ARC, Infineon C166/XC16x, National CR16, EFI Byte Code, Qualcomm Hexagon, TI
  TMS320C54x, Infineon TriCore, DEC VAX, XMOS XCore, Motorola M680X decoders and .NET CIL
  bytecode; ELF core-dump debugger loader/backtrace (`core_debug.blood`, `core_backtrace.blood`),
  sans-I/O GDB remote debug client/session (`gdb_debug.blood`) and server (`gdb_server.blood`)
  with bounded `--gdb-listen` network bridge (`gdb_net.blood`) and core/session backend adapter
  (`gdb_backend.blood`), AArch64 Linux debug regset/control model
  (`blure.debug/aarch64_linux.blood` + `aarch64_ptrace.blood`), x86-64 live hardware watchpoints
  (`blure.debug/ptrace_watch.blood` + `watchpoint.blood`), pure macOS/Windows debug models
  (`macos_debug.blood`, `windows_debug.blood`) + cross-platform backend facade (`backend.blood`),
  live GDB RSP tracee backend (`gdb_live_backend.blood`); ROM/cartridge
  (GB/NES/SNES/GBA/Genesis) detection in
  `Image.from_bytes`; SSE-group/AArch64-SVE decoder fallbacks; ESIL lifters for every dispatched
  architecture (x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/SPARC/6502/Z80/m68k/AVR/8051/Game Boy/
  SuperH/MSP430/XAP/i8080/H8/300H/6809/V810/SPC700/6800/65816/RL78/H8/500/MCS-96/OR1K/LoongArch/
  Xtensa/CHIP-8/i4004/eBPF/Alpha/RX/Propeller/M*CORE/ARC/C166/CR16/EBC/Hexagon/TMS320/TriCore/
  VAX/XCore/M680X) and bounded multi-arch emulation (`emulate_any`); 6502/Z80/8051/AVR/m68k/
  6809/65816/6800/Game Boy/SPC700 mini assemblers; capability-scoped native plugin host and
  multi-binary project model; DEX annotation set/item parser and .NET method body/exception
  parser; multi-arch switch-table recovery (x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/SPARC,
  exposed via `switch_tables`);
  pseudo-C decompilers (x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V/SPARC/M68K/WASM/6502/6800/
  65816/6809/Z80/Game Boy/SuperH/8051/AVR/SPC700/i8080/XCore/ARC/MSP430/V850/H8/300H/XAP/
  i4004/M680X/Xtensa/S390/M*CORE/V810/RL78/H8/500/MCS-96/OR1K/LoongArch/CHIP-8/eBPF/Alpha/RX/
  Propeller/C166/CR16/EBC/Hexagon/TMS320/TriCore/VAX/x86-32/Dalvik — every decoded arch now
  has a structured decompiler); Mach-O ObjC categories/protocols/properties/methods metadata;
  PDB DBI/section detail + address lookup, unified WASM module detail/validation, and full
  .NET metadata table parsing;
  with CFG structuring, type recovery and expression simplification; static analysis
  (function discovery, blocks,
  xrefs, callgraph, CFG, dataflow, SSA IR, stack vars, switch tables, noreturn,
  RTTI/vtables/classes, ABI, DWARF types, PDB C13 lines, multi-arch data xrefs, calling
  convention and struct recovery, richer C type parser); FLIRT/signatures, magic/inquiry,
  diff, ROP gadget search (x86-64/AArch64 + multi-arch), glibc heap chunks/arena/bins, basefind,
  PE certificates, raw firmware loading, hashes/entropy, archive member extraction; bounded write
  operations (`write_ops`: base64/duplicate/inc/dec), native session database (`session_db`),
  register profiles/directive parser, bounded task queue (`task_model`), function variables/name
  overrides (`function_vars`), procfs process-list parsers, layout presets (`layout`), stateful
  capability-scoped plugin runtime (`plugin_runtime`), bounded init-file model (`init_file`) and
  extended config/theme/keymap/multi-project models; byte search, hexdump and formatting helpers.
- `packages/blure.mcp` — MCP server (stdio or authenticated TLS HTTP) with structured tools:
  `open`, `info`, `list_sections`, `list_segments`, `list_symbols`, `list_imports`,
  `list_exports`, `list_strings`, `hexdump`, `seek`, `disassemble`, `list_functions`,
  `function_at`, `function_info`, `xrefs_to`, `xrefs_from`, `analyze`, `search_strings`,
  `search_bytes`, `list_relocs`, `read_bytes`, `call_graph`, `save_project`, `load_project`,
  `parse_type`, `list_types`, `apply_type`, `demangle`, `inquiry`, `diff_file`,
  `search_signature`, `patch_bytes`, `list_vtables`, `list_notes`, `resolve_indirect_calls`,
  `search_flirt`, `search_flirt_sig`, `list_loops`, `callers`, `callees`, `reachable_from`, `call_cycles`, `get_config`,
  `set_config`, `save_config`, `load_config`, `dwarf_lines`, `dwarf_functions`, `elf_versions`, `elf_symbol_version`,
  `elf_dynamic`, `list_rtti`, `switch_tables`, `disassemble_dalvik`, `list_resources`, `pe_debug`, `macho_exports`,
  `macho_fixups`, `lift_instruction`, `add_comment`, `list_comments`, `remove_comment`,
  `add_flag`, `list_flags`, `remove_flag`, `add_bookmark`, `list_bookmarks`,
  `remove_bookmark`, `pe_exports`, `pe_imports`, `stack_frames`, `dataflow`, `dwarf_aranges`,
  `list_noreturn`, `macho_binds`, `vtable_methods`, `debug_open`, `debug_close`,
  `debug_status`, `debug_add_breakpoint`, `debug_remove_breakpoint`,
  `debug_list_breakpoints`, `debug_add_thread`, `debug_select_thread`,
  `debug_set_register`, `debug_get_register`, `debug_read_memory`, `debug_write_memory`,
  `macho_rebases`, `macho_lazy_binds`, `macho_weak_binds`, `pe_load_config`, `pe_tls`,
  `pe_delay_imports`, `pe_bound_imports`, `elf_gnu_properties`, `elf_relr`, `dwarf_ranges`,
  `dwarf_locations`, `list_msvc_rtti`, `pseudocode`, `dwarf_addr`, `format_type`, `x86_flags`,
  `wasm_names`, `list_archive`, `verify_dex`, `wasm_types`, `list_versioned_symbols`,
  `elf_tls`, `dex_map_list`, `emulate`, `eval_esil`, `list_abi`, `dex_class_defs`,
  `elf_symbol_hash`, `list_classes`, `dex_code_info`, `dex_debug_info`, `dex_try`,
  `dwarf_expr_eval`, `live_debug_launch`/`attach`/`detach`/`kill`/`status`/`continue`/`step`/
  `registers`/`set_register`/`read_memory`/`write_memory`/`set_breakpoint`/`clear_breakpoint`,
  `decompile`, `search_rop`, `assemble`, `pdb_info`, `parse_ihex`, `parse_srec`,
  `java_class_info`, `dotnet_info`, `macho_codesign`, `elf_debuglink`, `elf_core`, `basefind`,
  `demangle_rust`, `wasm_sections`, `macho_fat`, `list_objc_classes`, `dwarf_cfi`,
  `macho_unwind`, `pe_rich`, `pdb_symbols`, `function_signature`, `list_data_xrefs`,
  `pdb_types`, `search_rop_aarch64`, `backtrace`, `firmware_hints`, `dex_class_data`,
  `dwarf_types`, `java_disassemble`, `aarch64_dataflow`, `pe_cert`, `riscv_dataflow`,
  `assemble_aarch64`, `plugin_load`/`list`/`show`/`enable`/`disable`/`remove`, `open_raw`,
  `open_rom`, `cil_disassemble`, `ssa`, `assemble_riscv`, `assemble_mips`,
  `calling_convention`, `struct_recover`, `hash_data`, `extract_archive`, `search_rop_multi`,
  `assemble_arm`/`thumb`/`ppc`/`sparc`/`6502`/`z80`/`8051`/`avr`/`m68k`/`6809`/`65816`/`6800`/
  `gb`/`spc700`, `pdb_lines`, `core_debug_info`, `core_debug_read`, `dex_annotations`,
  `dotnet_method_bodies`, `plugin_host_load`/`list`/`enable`/`disable`/`remove`/`command`,
  `save_multi_project`, `load_multi_project`, `pdb_lookup`, `wasm_detail`, `dotnet_tables`,
  `macho_objc_meta`, `write_base64`/`write_duplicate`/`write_increment`/`write_decrement`,
  `session_db_set`/`get`/`list`/`remove`, `heap_chunks`, `heap_arena`, `register_profile`,
  `task_create`/`update`/`list`/`cancel`, `rename_function`, `list_renames`,
  `function_var_add`/`list`/`edit`/`remove`, `plugin_runtime_dispatch_hook`/`invoke`/
  `state_set`/`state_get`/`state_list`/`state_remove`/`log` (251 tools total).
- `packages/protocol` — shared JSON wire DTOs (`Snapshot`, `InstructionInfo`, RPC requests) used
  by the daemon and TUI backend.
- `packages/blure-mcp` remote mode — TLS 1.3 HTTP server (`--listen`, bearer token, optional
  `--tls-cert/--tls-key`, auto-generated CA written to `--tls-ca-out`) exposing `/mcp` (MCP
  handshake-era sessions, optional one-shot SSE responses) and `/rpc/*` (daemon) endpoints.
- `packages/blure.tui` remote mode — `--connect https://HOST:PORT --token TOKEN --ca CA.pem`
  fetches a protocol snapshot and disassembly/bytes over the authenticated TLS daemon API.
- `packages/blure.tui` — multi-pane terminal UI: header, tab bar, sidebar lists (sections,
  functions, imports, exports, symbols, globals, classes, strings), headers/overview/segments/
  relocs/resources/xrefs/types/graph/annotations/structured-decompiler/DWARF-types/dataflow/
  structs/callconv/vtables/heap/flirt/basefind/sdb/processes/regprofile/plugins/projects/tasks/
  debug/maps/threads/stack/preferences panes (Phase 4 parity: generic `:filter`, `:write
  base64|dup|inc|dec`, `:hexdump <addr> [len]`, `:editstr`/`:editinsn`, `:rename`/`:var`,
  `:theme edit|reset`, `:keymap bind|unbind`, `:layout [name|list|next]`, `Dialog.Init` `:init`
  editor, `:plugin runtime ...`, project editing `:projects`/`:project label|seek|comment|notes|
  switch`/`:mapfile`/`:subbin`, tasks `:tasks`/`:task ...`), hexdump and disassembly panes
  (including JVM class methods via `:method`) with
  cursor scrolling, selection, Enter-to-seek, status bar; M68K/SPARC/multi-arch Pseudo; runtime
  themes/keymaps (`:theme`, `:keymap`), live local debug commands
  (`:dbg launch|attach|cont|step|bp|regs|mem|...`), PE
  certificate summary (`:pecert`), byte-pattern search (`:search bytes <hex>`), image hash
  summary (`:hash`), PDB C13 lines pane (`:pdb <path>`, `:pane pdb`/`:pdblines`), console mini
  assembler (`:asm <arch> <instruction>` including 6809/65816/6800), debug maps/threads/stack
  views (`:maps`, `:threads`, `:stack`/`:pane stack`), preferences (`:prefs`/`:pane prefs`),
  Help/Welcome/About overlays (`?`, `:help`, `:welcome`, `:about`), multi-binary `:project`
  commands (`list`/`add`/`remove`/`use`/`save`/`load`), local `:open <path>`, config
  updates (`:config set <key> <value>`), raw firmware CLI (`--raw <arch> [--base ADDR] [--bits
  N] [--big-endian] FILE`). Mouse: click tabs to switch panes, click a row to select it, click
  the selected row again to jump to it, click an instruction/hexdump line to seek there, wheel
  to scroll. `:` opens the Blood-native command console (`seek <addr>`, `pane <name>`, `search
  [text]`, `type <C decl>`, `save <path>`, `load <path>`, `pseudo [structured|flat]`, `theme`,
  `keymap`, `dbg ...`, `entry`, `help`, `quit`); `Tab` cycles panes. Headless `tui.TestApp` tests.

### Screenshots

`blure-tui /bin/ls` (captured from a real PTY session, rendered with xterm.js):

![blure-tui sections pane](docs/assets/tui-sections.png)

![blure-tui disassembly pane](docs/assets/tui-disassembly.png)

![blure-tui decompiler pane](docs/assets/tui-pseudo.png)

![blure-tui dataflow pane](docs/assets/tui-dataflow.png)

![blure-tui segments pane](docs/assets/tui-segments.png)

![blure-tui struct recovery pane](docs/assets/tui-structs.png)

![blure-tui calling convention pane](docs/assets/tui-callconv.png)

## Quick start

Requirements: Linux x86-64 (Haswell/Zen or newer, glibc 2.27+) or macOS 15+ arm64; Clang 16+.
The toolchain is pinned to Blood `0.0.25` by `workspace.blood`.

```sh
# Install Blood (see https://github.com/anomalyco/blood#get-started)
curl -fsSL https://blood-lang.org/install.sh | sh
export PATH="$HOME/.blood/bin:$PATH"

blood pkg lock
blood check
blood test

# Build both binaries
mkdir -p dist
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui

# Run
./dist/blure-tui /bin/ls
./dist/blure-mcp        # newline-delimited JSON-RPC over stdio
```

## Repository layout

```
workspace.blood          Blood workspace manifest (members, toolchain pin, grants)
blood-lint.json          Linter configuration (lexicon enabled)
packages/
  engine/                Reverse-engineering engine library (rizin port)
  blure.mcp/            MCP server + backend daemon binary
  blure.tui/            Terminal UI binary
docs/
  PORT_PLAN.md           Scope, parity inventory, phases, milestones
  ARCHITECTURE.md        Package graph, data model, MCP surface, transports
  WORKSTREAMS.md         Fanned-out contributor/agent workflow
  PHASE4_PARITY.md       Cutter UX/dialog/preferences parity sign-off checklist
  BLOOD_NOTES.md         Blood 0.0.25 syntax notes, gotchas, workarounds
  UPSTREAM.md            Cutter/rizin module mapping and attribution
  workstreams/           Self-contained briefs, one per workstream
.github/                 CI, issue and PR templates
```

## Contributing

Read [`CONTRIBUTING.md`](CONTRIBUTING.md), [`AGENTS.md`](AGENTS.md) (for coding agents), and
[`docs/WORKSTREAMS.md`](docs/WORKSTREAMS.md). Pick a workstream brief in `docs/workstreams/`,
open a branch, and send a PR.

## License

[AGPL-3.0-or-later](LICENSE). This project ports behavior from Cutter (GPL-3.0-or-later) and
rizin (LGPL-3.0-or-later); see [`NOTICE`](NOTICE) and [`docs/UPSTREAM.md`](docs/UPSTREAM.md) for
attribution. Blood itself is MIT-licensed and is used as an external toolchain/dependency.
