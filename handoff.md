# Handoff — blure (Blood Language Universal Reversing Everything)

Reconnect file for the autonomous porting session. Keep it updated (and tracked on `origin/main`)
so a fresh session can resume without relying on chat history. This is working handoff material,
not release documentation; remove/trim before publishing a release site.

## Current state (snapshot)

- Project: **blure** — native Blood port of Cutter (C++/Qt) and rizin (C), with a TUI
  (`blure-tui`), MCP server/daemon (`blure-mcp`), and shared protocol package.
- Public origin: `https://github.com/mgschiebel/blure` (branch `main`).
- Latest feature commit before this handoff update: `a7ef0d1`
  `[WS 35.1] Extend MCP decompile dispatch and add DWARF types, JVM disassembly and AArch64 dataflow tools`
  (waves 25-35 integrated; v0.5.0 tagged, post-tag commits on main).
- Version: **0.5.0** in `packages/*/package.blood` manifests and MCP server identity.
- Semver policy (recorded in `docs/DECISIONS.md`):
  - Stay on `0.x.y` while pre-1.0.
  - **1.0.0 is blocked** until Blood language reaches GA and TLS is GA/audited.
  - Existing tags: `v0.1.0` (initial pre-alpha), `v0.2.0` (multi-arch/format/MCP/TUI waves),
    `v0.3.0` (waves 25-28: debugger/MCP/TUI/format/decompiler breadth), `v0.4.0`
    (waves 29-32: daemon debug RPC, lifters, AArch64 decompiler, unwind/backtrace, plugin UI),
    `v0.5.0` (waves 33-34: remote backtrace/xrefs, ARM/MIPS/RISC-V/WASM decompilers, AVX-512,
    JVM bytecode, SPARC, DWARF types, raw firmware).
- Working directory is still `/home/mike/projects/blood-cutter`; repo/package/binary names are
  `blure`.
- `handoff.md` is now tracked on `main` as the reconnect mechanism.
- Gate currently passing: `blood check`, `blood lint` (0 findings), `blood test`
  (1959 tests passing), both binaries built, both headless PTY scripts passing, corpus
  (20 fixtures, 122 checks) + parser fuzz (480 mutations) + MCP arg fuzz (164 tools, 1010 calls)
  passing, secret scan ok; 164 MCP tools.
- Wave 35 integrated: MCP arch-aware `decompile` (ARM/Thumb/MIPS/RISC-V/WASM) + `dwarf_types`,
  `java_disassemble`, `aarch64_dataflow`; TUI multi-arch Pseudo pane; AArch64 mini assembler;
  Intel 8051 decoder; PE certificate table parser; RISC-V dataflow; PowerPC decompiler.
- Wave 34 integrated: SPARC dispatch + AVX-512 fallback; MCP `firmware_hints`/`dex_class_data`;
  remote `/rpc/debug/backtrace` + `/rpc/data_xrefs` with TUI remote `:dbg bt`/data xrefs;
  ARM/Thumb, MIPS and WASM decompilers; JVM bytecode disassembler; SPARC ESIL lifter; DWARF
  type DIE parser.
- Wave 33 integrated: MCP `list_data_xrefs`/`pdb_types`/`search_rop_aarch64`/`backtrace`;
  TUI function signatures + Xrefs data mode + `:dbg bt`; AArch64 dataflow/liveness; RISC-V
  structured decompiler; raw firmware Image builder + arch hints; EVEX/AVX-512 decoder subset;
  DEX class_data_item parser; SPARC V8/V9 decoder subset.
- Wave 30 integrated: `Arch.Avr` dispatch/ABI; 6502/Z80 lift+emulate wiring; MCP
  `dwarf_cfi`/`macho_unwind` (152 tools); TUI remote Debug pane/`:dbg` over `/rpc/debug/*`;
  m68k/AVR ESIL lifters; AArch64 structured decompiler; AArch64 crypto
  decoder; PE Rich header parser; expanded 20-fixture corpus/122 checks/480 fuzz mutations.
- Wave 29 integrated: AArch64 atomics dispatch + MCP `demangle_rust`, `wasm_sections`,
  `macho_fat`, `list_objc_classes` (150 MCP tools); daemon `/rpc/debug/*` live-debug endpoints
  + protocol DTOs; DWARF CFI `.eh_frame`/`.debug_frame` parser; Mach-O compact unwind
  (`__unwind_info`) parser; MOS 6502 and Z80 → ESIL lifters; plugin manifest JSON/file/registry
  loader; AVR decoder.
- Wave 28 integrated: `Image.from_bytes` detects big-endian ELF, Java `.class`, Intel HEX and
  S-record; `Arch.M68k` dispatch/analysis; TUI Pseudo pane structured decompiler + flat
  fallback (`:pseudo structured|flat`); GDB RSP transport buffer; AArch64 atomics decoder;
  Mach-O Objective-C metadata parser; typed locals/expression simplification in decompiler;
  Rust legacy+v0 demangler; Mach-O fat32/fat64 parser.
- Wave 27 integrated: engine dispatch for `Arch.M6502`/`Arch.Z80` + AVX2 fallback; 12 new
  MCP tools (`decompile`, `search_rop`, `assemble`, `pdb_info`, `parse_ihex`, `parse_srec`,
  `java_class_info`, `dotnet_info`, `macho_codesign`, `elf_debuglink`, `elf_core`, `basefind`;
  146 MCP tools total); TUI Debug pane + live `:dbg` commands; big-endian ELF loader;
  Motorola 68000 decoder; WASM data/element/global/memory/table parser; plugin manifest/
  registry model.
- Waves 25-26 integrated (26 workstreams): 6502/Z80 decoders, x86-64 ROP gadget search,
  PDB/MSF parser, GDB RSP codec + client state machine, Linux syscall tables, glibc heap
  chunk/safe-linking, x86-64 mini assembler (memory operands + extended forms), AVX2/BMI
  VEX decoder, MCP coverage of 10 more engine capabilities + destructive annotations, 73-fixture
  deterministic corpus + parser fuzz smoke, structured decompiler control-flow pass + x86-64
  type/expression recovery, runtime TUI themes/keymaps + `:theme`/`:keymap`, AArch64 debug
  primitives, Intel HEX/S-record parsers, basefind/pointer scan, Mach-O code signature
  superblob parser, ELF debuglink/CRC32 helpers, remote SSE POST responses + session cap/isolation,
  live ptrace `live_debug_*` MCP tools (launch/attach/detach/kill/step/continue/registers/memory/
  breakpoints), .NET/CLR metadata, Java class parser, ELF core notes. MCP now has 134 tools.
- Parallel Herdr waves 1-3 integrated (15/15): `dwarf.blood`, `elf_version.blood`,
  `pe_detail.blood`, `macho_detail.blood`, `x86_lift.blood`; `x86_avx.blood`,
  `x86_x87.blood`, `aarch64_fp.blood`, `thumb2.blood`, `dalvik.blood`; extended
  `ctypes.blood` (fn pointers/nested/anon/bitfields/qualifiers), `switch.blood`,
  `annotations.blood`, `dwarf_info.blood`, `riscv_c.blood`; wave 4: `mips_be.blood`,
  `ppc_be.blood`, `aarch64_mem.blood`, `archive.blood`, `aarch64_lift.blood`. Wave 5:
  `elf_dynamic.blood`, `rtti.blood`, `dex_try.blood`, `config.blood`, `aarch64_bitfield.blood`.
  Dispatcher wiring landed (`55cc59d`): AVX/x87/AArch64 FP+mem+bitfield/Thumb-2/RVC decode
  through `engine.decode_x86_64`/`decode_aarch64`/`decode_thumb`/`decode_riscv32|64` with
  `dispatch_tests.blood`. Wave 6:
  `pe_exports.blood`, `arm_vfp.blood`, `x86_sse_ext.blood`, `stackvars.blood`, and
  `packages/blure.tui/graph_layout.blood` (made package-private until a TUI pane wires it, to
  satisfy `unwired_export`). MCP has 66 tools (added `save_config`/`load_config` file
  persistence). Wave 7:
  `mips_fp.blood`, `riscv_fp.blood`, `aarch64_simd.blood`, `dex_debug.blood`,
  `dwarf_aranges.blood`; plus MCP `pe_exports`/`pe_imports`/`stack_frames` (69 tools) and
  SSE4/ARM VFP dispatch wiring (`1268432`). Wave 8:
  project v3 annotations persistence, `flirt_sig.blood`, `arm_lift.blood`,
  `dwarf_line_files.blood`, `cfg.blood`; wave-7 FP/SIMD dispatch wiring (`019a232`).
  Wave 9:
  TUI Graph pane wired via `graph_layout.blood` (`e1d8ea6`), `dataflow.blood`,
  `dwarf_expr.blood`, extended `demangle.blood` (`3f21db6`), `riscv_lift.blood`
  (`1063f2c`). Wave 10: TUI Annotations pane + console commands (`8e1341b`),
  `mips_lift.blood`, `aarch64_system.blood`, `riscv_system.blood`,
  `debug_session.blood` (pure debugger session model). Wave 11: `dwarf_ranges.blood`, `elf_hash.blood`, `arm_neon.blood`, `ppc_fp.blood`,
  `reloc_apply.blood`; system decoder dispatch + RISC-V/MIPS lift MCP (`92ab866`). Wave 12:
  `ppc_lift.blood`, `pe_tls.blood`, Dalvik dispatch wiring (`6f23f63`), TUI config
  save/load (`11b9751`); ptrace backend package (`packages/blure.debug`) still running. Wave 13:
  TUI applied types, `noreturn.blood`, `macho_bind.blood`, `vtable_methods.blood`, Dalvik
  analysis integration (`933efc2`); ptrace backend package `packages/blure.debug`
  (`e992339`, Regs lint fix); ARM NEON/PPC FP dispatch + PPC lift MCP (`7aa9ea2`). Wave 14: `macho_rebase.blood`, `pe_load_config.blood`, `abi.blood`, `emulate.blood`,
  `blure.debug/procfs.blood`; MCP pure debug-session tools (`debug_open`/`debug_close`/
  `debug_status`/breakpoints/threads/registers/memory, 88 tools). Wave 15:
  x86-32 dispatch+analysis integration, `ctype_format.blood`, `blure.debug/launch.blood`,
  `macho_bind_extra.blood`, `graph_export.blood`. Wave 16:
  `msvc_rtti.blood`, `emulate_multi.blood`, TUI `exportdot`/`exportcfg` console commands,
  `elf_gnu_property.blood`, `pe_delay_imports.blood`. Wave 17:
  protocol SSE framing (`packages/protocol/sse.blood`), `elf_relr.blood`,
  `dwarf_loclists.blood`, `pe_bound_imports.blood`, x86-32 x87/SSE4 register-form
  fallback (legacy x8632 tests updated). Wave 18:
  12 MCP tools for recent parsers (100 tools total), `dwarf_lookup.blood`, `pseudocode.blood`,
  `x86_flags.blood`, TUI Types pane using `ctype_format`. Wave 19:
  TUI Pseudocode pane (`30c1536`), MCP `pseudocode`/`dwarf_addr`/`format_type`/`x86_flags`
  (104 tools, `a2fe26c`), `dex_code_info.blood`, `dwarf_str.blood`. Wave 20:
  `thumb2_lift.blood`, `wasm_names.blood`, `dex_values.blood`, `dwarf_expr_run.blood`.
  Wave 21:
  `dalvik_lift.blood`, Thumb-2 lift dispatch (`arm_lift_dispatch_tests`), MCP `wasm_names`/
  `list_archive` (106 tools, `3ca789a`), TUI Graph CFG mode (`e9363ec`). Wave 22:
  `elf_versioned_symbols.blood`, `dex_annotations_dir.blood`, `wasm_types.blood`,
  `dex_header.blood` (Adler-32 + SHA-1 verify). Wave 23:
  MCP `verify_dex`/`wasm_types`/`list_versioned_symbols` (109 tools, `05810d4`),
  `dex_map_list.blood`, `elf_tls.blood`. Wave 24: TUI Classes/Vtables pane (`bdb1519`),
  MCP `elf_tls`/`dex_map_list` tools (111 tools, `17d8c21`), `dex_class_defs.blood`
  (`eeff525`). All wave worktrees removed and no blure workers are running; repo clean and
  synced with origin/main.
- Project v3 persistence (`642ea16`, annotations; v2 types at `cfea0c7`) stores session C types + applied-type associations
  (v1 files still load); MCP has 62 tools including module tools (`dwarf_lines`,
  `elf_versions`, `list_resources`, `pe_debug`, `macho_exports`, `macho_fixups`,
  `lift_instruction`, `dwarf_functions`, `switch_tables`, `elf_symbol_version`,
  `disassemble_dalvik`) and session annotation tools (`add/list/remove_comment`, `*_flag`,
  `*_bookmark`). Annotations are session-only (not yet persisted in project files).
- Main-thread integration since `a64a311`: MCP now has 62 tools; TUI console supports
  `save <path>` / `load <path>` JSON projects; standalone synthetic `tests/` corpus
  generator + MCP runner added and wired into CI; release checklist + tag workflow
  (`docs/RELEASES.md`, `.github/workflows/release.yml`, 1.0.0 gate) added.

## User working preferences / standing instructions

- Respond/commit in **waves**: one workstream per commit pushed directly to `origin/main`.
- **Continue autonomously without pausing** unless explicitly waiting on human input. The user
  assumes work continues; do not stop for routine check-ins.
- Keep `handoff.md` updated as the reconnect mechanism to avoid reset risk.
- Keep **1.0.0 blocked** on Blood GA + GA/audited TLS; continue semver `0.x` releases.
- Continue until **Wave 2 static parity is complete** (see remaining work below), using the
  decisions/records in `docs/DECISIONS.md` and `docs/WORKSTREAMS.md`.
- Commit per wave + push to `origin/main`; after each wave run the full gate and update docs
  status/counts/briefs.

## Environment

- Blood `0.0.25` pinned in `workspace.blood`, installed at `~/.blood/bin/blood`.
- `export PATH="$HOME/.blood/bin:$PATH"` before any Blood command.
- Linux x86-64 host (Omarchy). Do not resize the user's real terminal for tests; use headless
  PTY scripts.
- Git identity configured; `origin` = `https://github.com/mgschiebel/blure.git`.
- Cached Blood packages live under `~/.cache/blood/v1/pkgs/<hash>` (source readable; handy for
  `mcp`/`tui` APIs). `blood show --all <Symbol>` and `blood map <pkg>` inspect packages.
- Do not commit binaries in `dist/` (ignored). `handoff.md` is tracked now.

## Gate (must pass before each commit)

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood pkg lock                  # only if package.blood deps/grants changed; run sequentially
blood check
blood lint                      # currently 0 findings
blood test                      # currently 196 passing
python3 scripts/check_secrets.py # tracked-file secret scan (must print ok)
mkdir -p dist
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui

# Headless TUI (keys, SGR mouse, resize/SIGWINCH, clean exit)
python3 scripts/verify_tui_pty.py dist/blure-tui /bin/ls

# Headless remote (TLS+auth /health, 401s, /rpc/*, /mcp, TUI --connect, auth-error path)
python3 scripts/verify_remote_pty.py dist /bin/ls
```

Reference docs to read before writing code: `AGENTS.md`, `docs/BLOOD_NOTES.md`,
`docs/ARCHITECTURE.md`, `docs/WORKSTREAMS.md`, `docs/DECISIONS.md`, relevant
`docs/workstreams/WS-*.md`.

## Commits landed (newest feature first)

- `eeff525` WS-2.5 — DEX `class_def_item` parser + access flags (`dex_class_defs.blood`).
- `17d8c21` WS-2.15 — MCP `elf_tls`/`dex_map_list` tools (111 tools).
- `bdb1519` WS-2.13 — TUI Classes/Vtables pane with Enter-to-seek.

- `58c64b1` WS-2.4 — ELF PT_TLS parser (`elf_tls.blood`).
- `5baf769` WS-2.5 — DEX map_list parser (`dex_map_list.blood`).
- `05810d4` WS-2.15 — MCP `verify_dex`/`wasm_types`/`list_versioned_symbols` (109 tools).

- `faa2315` WS-2.5 — DEX header parse + Adler-32/SHA-1 verification (`dex_header.blood`).
- `2962a03` WS-2.5 — WASM types/import/export signatures (`wasm_types.blood`).
- `85fd2cb` WS-2.5 — DEX annotations directory parser (`dex_annotations_dir.blood`).
- `f9c1919` WS-2.4 — versioned ELF symbols helper (`elf_versioned_symbols.blood`).

- `e9363ec` WS-2.15 — TUI Graph pane CFG mode + `:graph` command.
- `3ca789a` WS-2.15 — MCP `wasm_names` + `list_archive` tools (106 tools).
- `5484394` WS-2.10 — Thumb-2 lift fallback in `lift_arm_at`.
- `f257d46` WS-2.10 — Dalvik → ESIL lifter (`dalvik_lift.blood`).

- `8295544` WS-2.4 — concrete DWARF expression executor (`dwarf_expr_run.blood`).
- `7f6c744` WS-2.5 — DEX encoded values/annotations (`dex_values.blood`).
- `885a8e9` WS-2.5 — WASM custom name section parser (`wasm_names.blood`).
- `99b3bb6` WS-2.10 — Thumb-2 → ESIL lifter (`thumb2_lift.blood`).

- `8f9079c` WS-2.4 — DWARF `.debug_str`/`.debug_line_str` helpers (`dwarf_str.blood`).
- `32b32a1` WS-2.5 — DEX `code_item` metadata + line lookup (`dex_code_info.blood`).
- `a2fe26c` WS-2.15 — MCP `pseudocode`/`dwarf_addr`/`format_type`/`x86_flags` (104 tools).
- `30c1536` WS-2.10 — TUI Pseudocode pane + `:pseudo` command.

- `8d3283a` WS-2.15 — TUI Types pane rendered via `ctype_format` + applied summaries.
- `b0a1c8e` WS-2.1 — x86-64 flag-effects table (`x86_flags.blood`).
- `f9c0233` WS-2.10 — bounded pseudo-C renderer (`pseudocode.blood`).
- `c7bd3aa` WS-2.4 — DWARF address lookup helpers (`dwarf_lookup.blood`).
- `06fb1fe` WS-2.15 — 12 MCP tools for recent parsers (100 tools).

- `bfb5016` WS-2.1 — x86-32 x87/SSE4 register-form fallback + legacy test update.
- `1e26028` WS-2.5 — PE bound-import directory parser (`pe_bound_imports.blood`).
- `4ef4be2` WS-2.4 — DWARF `.debug_loc`/`.debug_loclists` parser (`dwarf_loclists.blood`).
- `bfae6e8` WS-2.4 — ELF RELR parser/apply (`elf_relr.blood`).
- `d07a16a` WS-2.12 — bounded SSE framing parser/encoders (`protocol/sse.blood`).

- `9b8cb14` WS-2.5 — PE delay-load imports parser (`pe_delay_imports.blood`).
- `3bf418e` WS-2.4 — ELF `.note.gnu.property` parser (`elf_gnu_property.blood`).
- `f66ac60` WS-2.15 — TUI `exportdot`/`exportcfg` Graph DOT commands.
- `6f2a4f7` WS-2.10 — multi-arch straight-line ESIL emulation (`emulate_multi.blood`).
- `db715dc` WS-2.5 — MSVC RTTI type-descriptor scanner (`msvc_rtti.blood`).

- `2191914` WS-2.6 — Graphviz DOT export + summaries (`graph_export.blood`).
- `334a540` WS-2.5 — Mach-O lazy/weak bind stream helpers (`macho_bind_extra.blood`).
- `39cd1df` WS-3.1 — ptrace debug launch/attach/run-to-breakpoint (`blure.debug/launch.blood`).
- `667766a` WS-2.7 — bounded C type declaration formatter (`ctype_format.blood`).
- `e49242f` WS-2.1 — x86-32 dispatch + analysis integration.

- `11cac38` WS-2.5 — PeLoadConfig lint fix.
- `7ce5dc4` WS-3.1 — `/proc` maps + thread-id parsers (`blure.debug/procfs.blood`).
- `4fc36e8` WS-2.10 — bounded straight-line x86-64 ESIL emulator (`emulate.blood`).
- `1c5a897` WS-2.6 — ABI/calling-convention descriptors (`abi.blood`).
- `7fd9036` WS-2.5 — PE load config directory parser (`pe_load_config.blood`).
- `ff4a0f7` WS-2.5 — Mach-O dyld rebase opcode parser (`macho_rebase.blood`).
- `b48cf28` WS-3.4 — MCP pure debug-session tools (88 tools).
- `de6cf88` WS-2.5/2.6/2.8 — MCP `list_noreturn`/`macho_binds`/`vtable_methods` (76 tools).

- `4b8efea` WS-2.6 — noreturn detection (`noreturn.blood`).
- `e992339` WS-3.1 — Linux x86-64 ptrace backend package (`packages/blure.debug`).
- `933efc2` WS-2.5 — Dalvik analysis functions/blocks/branch xrefs (`anal.blood`).
- `f6eebe9` WS-2.8 — vtable method slot name resolution (`vtable_methods.blood`).
- `f158f30` WS-2.5 — Mach-O dyld bind opcode parser (`macho_bind.blood`).
- `2b36673` WS-2.15 — TUI apply/unapply type at address + persistence.
- `7aa9ea2` WS-2.1/2.3/2.10 — ARM NEON/PPC FP dispatch; PPC lift; PPC FP opcode fix.

- `11b9751` WS-2.15 — TUI config save/load commands + applied display counts.
- `6f23f63` WS-2.5 — Dalvik/DEX generic disassembly dispatch.
- `47a5487` WS-2.5 — PE TLS directory parser (`pe_tls.blood`).
- `6ee3920` WS-2.10 — PowerPC → ESIL lifter (`ppc_lift.blood`).
- `ff6840b` WS-2.3 — ARM32 NEON/AdvSIMD decoder (`arm_neon.blood`).
- `889d384` WS-2.6 — ELF relocation application (`reloc_apply.blood`).
- `f3331dd` WS-2.3 — PPC FP decoder (`ppc_fp.blood`).
- `006af22` WS-2.4 — ELF SysV/GNU hash parser + lookup (`elf_hash.blood`).
- `5c8de63` WS-2.4 — DWARF `.debug_ranges`/`.debug_rnglists` parser (`dwarf_ranges.blood`).
- `92ab866` WS-2.2/2.3/2.10 — AArch64/RISC-V system dispatch; RISC-V/MIPS lift MCP.

- `1b76ef9` WS-3.4 — pure debugger session model (`debug_session.blood`).
- `d9c1abc` WS-2.3 — RISC-V SYSTEM/CSR/FENCE decoder (`riscv_system.blood`).
- `d2edb66` WS-2.2 — AArch64 system/hint/barrier/exception decoder (`aarch64_system.blood`).
- `89e83b5` WS-2.10 — MIPS32 → ESIL lifter (`mips_lift.blood`).
- `8e1341b` WS-2.15 — TUI Annotations pane + console commands.
- `1063f2c` WS-2.10 — RISC-V RV32I/RV64I+RVC → ESIL lifter (`riscv_lift.blood`).
- `ed14735` WS-2.4/2.6 — MCP `dataflow` + `dwarf_aranges` tools (73 tools).
- `3f21db6` WS-2.8 — demangler guard/TLS/thunk/transaction prefixes + caps.
- `e1d8ea6` WS-2.13 — TUI Graph pane wired through `graph_layout.blood`.
- `f6bd173` WS-2.6 — x86-64 def/use + block liveness (`dataflow.blood`).
- `5e91d15` WS-2.4 — DWARF location expression evaluator (`dwarf_expr.blood`).
- `c690418` — MCP multi-arch `lift_instruction`, `list_loops`, `search_flirt_sig` (71 tools).

- `2a12719` WS-2.6 — CFG utilities (`cfg.blood`: dominators/post-dominators/loops/RPO).
- `836d4ed` WS-2.10 — ARM/Thumb → ESIL lifter (`arm_lift.blood`).
- `ff92497` WS-2.9 — FLIRT `.sig` binary parser + CRC16 (`flirt_sig.blood`).
- `68463f1` WS-2.4 — DWARF `.debug_line` dir/file table parser (`dwarf_line_files.blood`).
- `642ea16` WS-2.15 — project v3 annotations persistence (v1/v2 compatible).
- `019a232` WS-2.2/2.3 — dispatch MIPS FP, RISC-V FP, AArch64 SIMD (530 tests).

- `327b354` WS-2.4 — DWARF `.debug_aranges` parser (`dwarf_aranges.blood`).
- `52089eb` WS-2.2 — AArch64 AdvSIMD vector decoder depth (`aarch64_simd.blood`).
- `f3bb04b` WS-2.3 — MIPS COP1 floating-point decoder (`mips_fp.blood`).
- `c9f7cb6` WS-2.5 — DEX `debug_info_item` state machine (`dex_debug.blood`).
- `bda1973` WS-2.3 — RISC-V F/D floating-point decoder (`riscv_fp.blood`).
- `1268432` WS-2.1/2.3/2.5/2.6 — SSE4/ARM VFP dispatch; MCP PE detail + stack frames (69 tools).

- `ba89827` WS-2.15 — MCP `save_config`/`load_config` + graph layout lint fix (66 tools).
- `8e66c86` WS-2.13 — deterministic layered graph layout (`blure.tui/graph_layout.blood`).
- `598dc3e` WS-2.6 — x86-64 stack frame / local variable summary (`stackvars.blood`).
- `02e12f4` WS-2.1 — SSSE3/SSE4 x86-64 decoder extension (`x86_sse_ext.blood`).
- `6bb175a` WS-2.3 — ARM32 VFP decoder (`arm_vfp.blood`).
- `f9686dd` WS-2.5 — PE export/import directory parser (`pe_exports.blood`).
- `484a4ec` WS-2.4/2.8 — MCP `elf_dynamic`, `list_rtti` (64 tools, 444 tests).

- `15e12a6`/`55cc59d` — decoder dispatch wiring + AArch64 bitfield fallback (443 tests).
- `45f3e0d` WS-2.2 — AArch64 bitfield/EXTR/mul/div decoder (`aarch64_bitfield.blood`).
- `87ebb3e` WS-2.15 — persisted config model (`config.blood`).
- `28e3612` WS-2.5 — DEX try/catch parser (`dex_try.blood`).
- `102bf53` WS-2.8 — Itanium RTTI hierarchy parser (`rtti.blood`).
- `55cc59d` WS-2.4 — ELF `.dynamic` parser (`elf_dynamic.blood`).

- `db4e7b5` WS-2.10 — AArch64 → ESIL lifter (`aarch64_lift.blood`).
- `0fe4198` WS-2.5 — ar + ZIP archive metadata parser (`archive.blood`).
- `43d2479` WS-2.2 — AArch64 pre/post-index + atomic memory decoder (`aarch64_mem.blood`).
- `6d3837e` WS-2.15 — MCP session annotation tools (comments/flags/bookmarks; 62 tools).
- `b96e967` WS-2.3 — big-endian PPC decoder (`ppc_be.blood`).
- `c717ff6` WS-2.3 — big-endian MIPS decoder (`mips_be.blood`).
- `6df26be` — MCP `dwarf_functions`, `switch_tables`, `elf_symbol_version`, `disassemble_dalvik`.

- `9bca48c` WS-2.3 — RISC-V RVC compressed decoder (`riscv_c.blood`).
- `39986c5` WS-2.4 — DWARF `.debug_abbrev`/`.debug_info` parser (`dwarf_info.blood`).
- `7084aef` WS-2.15 — annotations model (`annotations.blood`: comments/flags/bookmarks).
- `9893524` WS-2.6 — x86-64 switch/jump-table detection (`switch.blood`).
- `7d3429c` WS-2.7 — C type grammar extension (`ctypes.blood`).
- `8c32510` WS-2.2 — AArch64 FP/SIMD decoder (`aarch64_fp.blood`).
- `cfea0c7` WS-2.7/2.15 — project v2 type/applied persistence (v1 compatible).
- `8a1e841` WS-2.5 — Dalvik bytecode decoder (`dalvik.blood`).
- `86ba355` WS-2.3 — Thumb-2 32-bit decoder (`thumb2.blood`).
- `7b81ef6` WS-2.1 — x86-64 AVX/VEX decoder (`x86_avx.blood`).
- `5757442` WS-2.1 — x87 FPU decoder (`x86_x87.blood`).
- `c2fd171` WS-2.4/2.5/2.10 — MCP DWARF/ELF-version/PE/Mach-O detail + lift tools (49 tools).
- `cfe51a9` — release checklist + tag workflow (1.0.0 gate).
- `67b0183`/`ee8930f` — wave 3/4 briefs.

- `71f72ec` WS-2.5 — Mach-O export trie + chained fixups parser (`macho_detail.blood`).
- `36fe930` WS-2.10 — x86-64 → ESIL lifter (`x86_lift.blood`).
- `b47b32a` WS-2.5 — PE debug/PDB, resource tree and base-reloc parsers (`pe_detail.blood`).
- `3c27f98` WS-2.4 — ELF GNU symbol versioning parser (`elf_version.blood`).
- `df93b38` WS-2.4 — DWARF v2-4 `.debug_line` parser (`dwarf.blood`).
- `e617539` WS-2.15/CI — standalone synthetic `tests/` corpus generator + MCP runner (in CI).
- `0125a41` WS-2.15 — TUI console `save`/`load` JSON project commands.
- `2983a9e` WS-2.6 — MCP `callers`, `callees`, `reachable_from`, `call_cycles`.
- `2043457` WS-2.4/2.5/2.6/2.8/2.9 — MCP `list_vtables`, `list_notes`,
  `resolve_indirect_calls`, `search_flirt` (38 tools).
- `0477eab`/`203244d` — next parallel wave briefs (DWARF/versioning/PE/Mach-O/lift; AVX/x87/
  AArch64 FP/Thumb-2/Dalvik).
- `a64a311` WS-2.5/2.6 — WASM disassembly wired into `engine.disassemble`/TUI/MCP (skip local
  declarations) + MCP `patch_bytes` tool.
- `65fa7a1` WS-2.6 — call graph utilities (`callgraph.blood`: build/callers/callees/reachable/SCC).
- `ca11d14` WS-2.5 — WASM bytecode decoder foundation (`wasm_code.blood`).
- `539faf3` WS-2.6 — binary patching API foundation (`patch.blood`).
- `bf33bcd` WS-2.9 — FLIRT `.pat` signature parser/matcher (`flirt.blood`).
- `7a4e6a5` WS-2.8 — demangler improvements (base36 substitutions/nested ctors/conversion ops).
- `6c6e5d7` WS-2.3 — x86 32-bit decoder (`x8632.blood`).
- `5842887` WS-2.10 — ESIL-style IL VM (`il.blood`).
- `584b75c` WS-2.8 — C++ class/RTTI/vtable extraction (`classes.blood`).
- `ec6e5a0` WS-2.4 — ELF note/build-id parsing module (`elf_notes.blood`).
- `c7247ad` WS-2.6 — x86-64 indirect call resolution via GOT/relocations (`resolve.blood`).
- `91ae12b` WS-2.7 — TUI Types pane (`9`, `:type <C decl>`) + tests.
- `51a9dea` WS-2.9 — MCP `search_signature` tool + tests.
- `f9e1e66` WS-2.9 — signature matching module (`sign.blood`: parse/match/search/image).
- `63d279b` WS-2.8/2.9 — MCP `demangle`/`inquiry`/`diff_file` tools + tests.
- `80c1fc9` WS-2.9 — file magic/inquiry module (`magic.blood`) + Mach-O endian fix.
- `71c60fb` WS-2.8 — Itanium C++ demangler (`demangle.blood`).
- `4d5fe7a` WS-2.9 — bounded binary diff module (`diff.blood`).
- `d23018a` WS-2.7 — MCP `apply_type` address associations + `list_types` applied entries.
- `6080748` WS-2.15 — MCP session config (`get_config`/`set_config`, default sizes/counts).
- `d74f04b` WS-2.7 — MCP `parse_type`/`list_types` + session type store.
- `2c462c6` WS-2.7 — C type parser foundation (structs/unions/enums/typedefs/pointers/arrays).
- `c7081da` WS-2.5 — DEX loader (tables, code symbols, sections/strings).
- `a4b528f` — release bump to 0.2.0 (tag `v0.2.0`).
- `79c7910` WS-2.5 — COFF object loader (sections/symbols/imports/relocs/strings).
- `4094ee8` WS-2.1 — x86-64 bit-scan/count, double-shifts, SSE2 moves/converts/shuffles.
- `07c0539` WS-2.2 — AArch64 depth: STP/LDP, CSEL*, literal LDR, sized/signed load/store,
  ADR/ADRP data xrefs.
- `8cc8528` WS-2.15 — native JSON project save/load MCP tools.
- `54cbd47` WS-2.5 — WASM module loader.
- `3515e85` WS-2.13 — TUI xrefs pane + `/rpc/xrefs` + remote sync.
- `d8600ee` WS-2.16 — MCP resources + prompts over stdio/HTTP + unified event dispatch.
- `1435c77` WS-2.3 — PowerPC common decoder, ELF mapping, analysis, TUI arch.
- `3871c67` WS-2.3 — MIPS32/64 common decoder, ELF mapping, analysis, TUI arch; versioning policy.
- `9bdbc7b` (tag `v0.1.0`) WS-2.3 — ARM A32/Thumb common decoder, ELF32 Thumb mapping,
  analysis blocks.
- `b1aec54` WS-2.13 — TUI string search command + RISC-V display support.
- `6ee9d90` WS-2.6 — multi-arch analysis: AArch64/RISC-V blocks + call/jump/cond xrefs.
- `a23c580` WS-2.3 — RISC-V RV32I/RV64I+M decoder + generic dispatch.
- `da9f94a` WS-2.4 — ELF32 loader.
- `ae3060a` WS-2.1 — x86-64 decoder breadth (string/flag/system/IO/loop/moffs + SSE subset).
- `9443f6a` — rename project to blure (`blure.mcp`, `blure.tui`, `blure.protocol`).

## Packages / current implementation

| Package | Status |
|---|---|
| `packages/engine` | Formats: ELF64 (sections/segments/symbols/strings/relocs/needed/interp/soname), ELF32 LE (`elf32.blood`: headers/sections/segments/symbols/relocs/dynamic/interp, ARM Thumb entry bit), PE32+ (`pe.blood`), Mach-O 64 thin+fat (`macho.blood`), COFF object (`coff.blood`: sections, inline/string symbols/imports, relocs, strings), DEX (`dex.blood`: strings/types/methods/class defs, class_data method code symbols, synthetic sections), WASM (`wasm.blood`: sections/imports/exports/code offsets/start entry/strings). Decoders: x86-64 (`arch.blood`: integer/branch/mem/string/flag/system/IO/moffs/segment/loop, SSE subset, bit-scan/count, double-shifts, SSE2 converts/shuffles; AVX/x87 missing), AArch64 (`arch.blood`: int/branch/mem/sys, STP/LDP, CSEL*, literal LDR, sized/signed loads/stores, ADR/ADRP), ARM A32 + Thumb common (`arm.blood`), MIPS32/64 LE common (`mips.blood`), PPC LE common (`ppc.blood`), RISC-V RV32I/RV64I+M (`riscv.blood`); generic `disassemble` + `arch_supports_disassembly`. Analysis (`anal.blood`): recursive functions/blocks/Call/Jump/CondJump xrefs for x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V, x86 main heuristic + RIP-relative Data xrefs, AArch64 ADR/ADRP Data xrefs. C type parser (`ctypes.blood`: structs/unions/enums/typedefs/pointers/arrays + LP64 layout + `TypeParseError`). Demangler (`demangle.blood`: common Itanium `_Z` names/templates/operators/ctors/specials/locals). Magic inquiry (`magic.blood`: `identify`/`detect_format` for ELF/PE/Mach-O/COFF/DEX/WASM/archives/images/docs/scripts). Binary diff (`diff.blood`: `diff_bytes` bounded prefix/suffix/hunks). Signatures (`sign.blood`: parse hex/wildcard/nibble patterns, match/search buffers and mapped image sections). ELF notes (`elf_notes.blood`: `parse_elf_notes`, `elf_build_id[_hex]`). Indirect call resolution (`resolve.blood`: x86-64 RIP-relative GOT/PLT calls). x86-32 decoder (`x8632.blood`). ESIL-style VM (`il.blood`). C++ classes/vtables (`classes.blood`). FLIRT `.pat` parser (`flirt.blood`). Binary patch API (`patch.blood`). WASM bytecode decoder (`wasm_code.blood`). Call graph utilities (`callgraph.blood`). Parallel-wave additions: `dwarf.blood` (line rows), `dwarf_info.blood` (units/functions), `elf_version.blood` (GNU symbol versions), `pe_detail.blood` (debug/PDB/resources/relocs), `macho_detail.blood` (exports/chained fixups), `x86_lift.blood` (x86-64→ESIL), `aarch64_fp.blood` (FP/SIMD), `x86_avx.blood` (VEX/AVX), `x86_x87.blood` (x87), `thumb2.blood`, `dalvik.blood`, `riscv_c.blood` (RVC), `switch.blood`, `annotations.blood`, `macho_detail`/`pe_detail`/`elf_version`, `mips_be.blood`, `ppc_be.blood`, `aarch64_mem.blood`, `archive.blood`, `aarch64_lift.blood`, `elf_dynamic.blood`, `rtti.blood`, `dex_try.blood`, `config.blood`, `aarch64_bitfield.blood`, `dispatch_tests.blood`, `pe_exports.blood`, `arm_vfp.blood`, `x86_sse_ext.blood`, `stackvars.blood`, `graph_layout.blood`, `mips_fp.blood`, `riscv_fp.blood`, `aarch64_simd.blood`, `dex_debug.blood`, `dwarf_aranges.blood`, `project v3 annotations`, `flirt_sig.blood`, `arm_lift.blood`, `dwarf_line_files.blood`, `cfg.blood`, `dataflow.blood`, `dwarf_expr.blood`, `riscv_lift.blood`, `mips_lift.blood`, `aarch64_system.blood`, `riscv_system.blood`, `debug_session.blood`,
  `dwarf_ranges.blood`, `elf_hash.blood`, `arm_neon.blood`, `ppc_fp.blood`,
  `reloc_apply.blood`, `ppc_lift.blood`, `pe_tls.blood`, `noreturn.blood`,
  `macho_bind.blood`, `vtable_methods.blood`, `macho_rebase.blood`, `pe_load_config.blood`,
  `abi.blood`, `emulate.blood`, `ctype_format.blood`, `graph_export.blood`,
  `macho_bind_extra.blood`, `msvc_rtti.blood`, `emulate_multi.blood`, `elf_gnu_property.blood`,
  `pe_delay_imports.blood`, `pe_bound_imports.blood`, `elf_relr.blood`, `dwarf_loclists.blood`, `dwarf_lookup.blood`,
  `pseudocode.blood`, `x86_flags.blood`, `dex_code_info.blood`, `dwarf_str.blood`, `thumb2_lift.blood`, `wasm_names.blood`, `dex_values.blood`, `dwarf_expr_run.blood`, `dalvik_lift.blood`, `elf_versioned_symbols.blood`,
  `dex_annotations_dir.blood`, `wasm_types.blood`, `dex_header.blood`, `dex_map_list.blood`, `elf_tls.blood`, `dex_class_defs.blood`,
  `packages/protocol/sse.blood`, `packages/blure.debug` (ptrace + procfs + launch); C parser now covers fn pointers/nested/anon/bitfields/qualifiers. |
| `packages/protocol` | Wire DTOs: Snapshot, InstructionInfo, FunctionInfo, XrefInfo/XrefsRequest/Response, ProjectFile v1, RPC structs, conversions (`xrefs_to_from_analysis`, etc.). |
| `packages/blure.mcp` | 111 MCP tools: `dwarf_lines`, `elf_versions`, `list_resources`, `pe_debug`, `macho_exports`, `macho_fixups`, `lift_instruction`,  `open`, `info`, `list_sections`, `list_segments`, `list_symbols`, `list_imports`, `list_exports`, `list_strings`, `hexdump`, `seek`, `disassemble`, `list_functions`, `function_at`, `function_info`, `xrefs_to`, `xrefs_from`, `analyze`, `search_strings`, `search_bytes`, `list_relocs`, `read_bytes`, `call_graph`, `save_project`, `load_project`, `parse_type`, `list_types`, `apply_type`, `demangle`, `inquiry`, `diff_file`, `search_signature`, `patch_bytes`, `list_vtables`, `list_notes`, `resolve_indirect_calls`, `search_flirt`, `callers`, `callees`, `reachable_from`, `call_cycles`, `get_config`, `set_config`. Resources (`blure://session/info`, `blure://binary/{snapshot,functions,relocs}`), prompts (`triage`, `explain_function`, `find_strings`), unified `dispatch_event` for stdio/HTTP/tests, TLS+auth HTTP (`--listen`), `/rpc/open|snapshot|disassemble|read|functions|xrefs`, session config defaults, in-memory type store, JSON projects. |
| `packages/blure.tui` | 11 panes: Sections, Functions, Imports, Exports, Strings, Disassembly, Hexdump, Xrefs (`8`), Types (`9`), Graph (`0`), Annotations (`a`); search filters Strings; `:type <C decl>` parses types into Types pane; remote TLS `--connect`; console (`seek`, `pane`, `search [text]`, `type`, `entry`, `help`, `quit`), mouse, resize, compact tab labels <100 cols, RISC-V/ARM/Thumb/MIPS/PPC display arch checks. |

## Known limitations / Wave 2 debt (intentional partial slices)

- **WS-2.7 types**: C parser subset (no function pointers, bitfields, anonymous/nested structs,
  forward typedefs, full C11 grammar); `apply_type` MCP and TUI Types pane (`9`, `:type`) done;
  session/TUI types and applied associations are not persisted in projects.
- **WS-2.15 projects/config**: project file only path + seek; no annotations/flags/comments;
  no TUI project commands; config is session-local MCP defaults only (no persisted config,
  theme/keymap/layout settings).
- **WS-2.4**: little-endian ELF32 loader and ELF notes/build-id parsing done; versioned
  symbols, DWARF, big-endian and loader/MCP integration remain.
- **WS-2.5 formats**: WASM bytecode decoder foundation (`wasm_code.blood`) done but not wired
  into `engine.disassemble`/TUI; PE detail missing (resources/relocs/PDB/export detail); Mach-O detail
  missing (rebases/chained fixups); ELF64/ELF32 detail missing (versioned symbols/notes/DWARF/
  big-endian); no raw/firmware/BIOS/archive loaders; DEX/WASM/Dalvik/WASM decoders missing
  (loaders are metadata-only).
- **WS-2.1/2.2/2.3 arches**: x86-64 lacks AVX/VEX, x87, remaining SSE2/SSSE3/group/privileged
  forms; x86-32 decoder foundation in `x8632.blood`; AArch64 lacks full opcode map, post/pre-index single loads, FP/SIMD,
  atomics; ARM lacks full Thumb-2/media/VFP/IT/NEON; MIPS lacks BE/COP/DSP/MMI/MIPS16;
  PPC lacks BE/rotates/bitfields/indexed/Altivec/VSX; RISC-V lacks RVC/FP/vector/crypto.
- **WS-2.6 analysis**: x86-64 indirect call resolution via GOT/relocations, binary patch API
  (`patch.blood`) and call-graph utilities (`callgraph.blood`) done
  (`resolve.blood`); indirect jump/register calls, switch tables, variables, types/
  calling-convention inference, noreturn detection, non-x86 indirect forms and ADRP+ADD/RISC-V
  AUIPC data xref fusion remain.
- **WS-2.8**: Itanium demangler (base36 subs/nested ctors/conversion ops), MCP `demangle` tool,
  and ELF class/vtable/typeinfo extraction (`classes.blood`) done; RTTI hierarchy/method labels,
  Mach-O/PE C++, TUI/MCP class panes remain.
- **WS-2.9**: file magic/inquiry, bounded binary diff, MCP `inquiry`/`diff_file`/`search_signature`
  tools, FLIRT-style signatures (`sign.blood`) and IDA `.pat` parser (`flirt.blood`) done;
  binary `.sig` formats, CRC verification and TUI integration remain.
- **WS-2.10**: ESIL-style stack VM foundation (`il.blood`) done; per-arch lifters, alias widths,
  syscalls, execution/emulation integration and MCP/TUI wiring remain.
- **WS-2.12 remote**: single-request HTTP handshake sessions; no SSE/streaming/multi-request
  notifications; `/rpc` has one shared engine session (no per-client isolation).
- **WS-2.13/2.14 TUI**: no graph/CFG/call-graph, decompiler, menus/overlays, themes/keymap/
  config; console has only seek/pane/search/entry/help/quit.
- **Wave 3+**: debugger, decompiler, plugins/Lua, project/config persistence, standalone
  test corpus/fuzzing/benchmarks/packaging/docs site not started.
- Blood 0.0.25/TLS/crypto are pre-alpha/unaudited; remote TLS auth is accepted risk documented
  in SECURITY/DECISIONS; 1.0.0 remains blocked.

## Next session starting point — build workflows (user-selected)

The user asked to pick back up with **build workflows** next session. Suggested concrete start:

1. **Wire new engine modules into the build/dispatch surface** (and update tests/docs/counts):
   - DONE: WASM decoder dispatch/arch support and MCP `patch_bytes` (`a64a311`); MCP
     `list_vtables`, `list_notes`/build-id, `resolve_indirect_calls`, `search_flirt`,
     `callers`/`callees`/`reachable_from`/`call_cycles` (`2043457`, `2983a9e`); TUI
     `save`/`load` project commands (`0125a41`).
   - TODO: annotate `patch_bytes` with MCP destructive hint; wire new engine modules
     (`dwarf`, `elf_version`, `pe_detail`, `macho_detail`, `x86_lift`, next wave decoders)
     into loaders/MCP/TUI; add `list_classes` distinct from `list_vtables` if needed.
2. **Harden CI/build workflows**: verify `.github/workflows/ci.yml` covers secret scan,
   `blood pkg lock --check`/fetch, check/lint/test, both binary builds, MCP smoke, both PTY
   scripts. Add release/tag workflow or documented release checklist for semver (`v0.3.0`
   candidate after integration batch; 1.0.0 still blocked on Blood GA + audited/GA TLS), artifact
   naming/checksums and packaging notes; keep binaries out of git.
3. **Tests/corpus**: scaffold standalone `tests/` corpus/fixture generator + runner required by
   DECISIONS, add regression tests for the newly wired tools/dispatchers, fuzz/property seeds
   for parsers.
4. Then resume remaining Wave 2 workstreams below (PE/Mach-O/ELF detail, full FLIRT `.sig`,
   arch/analysis depth, TUI/console parity, remote streaming).

## Next steps (suggested wave order toward Wave 2 static parity)

1. **WS-2.7 finish**: TUI types pane, richer C grammar (function pointers, bitfields,
   anonymous structs, forward decls), type/address-association persistence in projects.
2. **WS-2.15 finish**: annotations/flags/comments model in engine/protocol/projects, TUI
   `save`/`load` project commands, persisted config + theme/keymap foundation.
3. **WS-2.8**: classes/RTTI/vtable detection in engine, MCP demangle/list_classes/
   list_vtables and TUI pane (Itanium demangler already in `demangle.blood`).
4. **WS-2.9**: full FLIRT `.sig`/`.pat` format support and MCP/TUI signature UI (basic
   signatures, magic/inquiry, diff and MCP magic/diff tools already in place).
5. **WS-2.10**: IL/ESIL or RzIL-style VM, x86-64 emulation subset, syscall stubs, MCP/TUI hooks.
6. **WS-2.4/2.5 depth**: ELF versioned symbols/notes/DWARF, PE relocs/resources/PDB/export
   detail, Mach-O rebases/chained fixups, raw/firmware/archives, WASM/Dalvik decoders.
7. **WS-2.1/2.2/2.3 completeness**: x86-64 AVX/x87/more SSE, x86 32-bit, AArch64 remaining,
   ARM/Thumb-2 full, big-endian MIPS/PPC, RVC/FP/vector gaps.
8. **WS-2.6 depth**: indirect/PLT/GOT resolution, switch tables, variables/types/calling
   conventions/noreturn.
9. **WS-2.13/2.14 TUI**: graph/call-graph/CFG canvas, decompiler pane once IL exists, console
   command expansion, menus/overlays, themes/keymap/config.
10. **WS-2.12 follow-up**: SSE streaming, persistent MCP sessions, per-session daemon isolation.
11. Write remaining Wave 2 briefs in `docs/workstreams/`; scaffold standalone `tests/` corpus
    before full port completion (required by DECISIONS).

## Blood 0.0.25 notes added since BLOOD_NOTES

- `if let` is rejected: use `if expr is .Some(x) { ... }` (binding form works).
- `?` only works in functions whose return/failure type accepts it; for `Image`-returning
  parsers use `?? 0` (and ensure parens: `(u32_le(...) ?? 0).to_u64()`, not
  `u32_le(...) ?? 0.to_u64()` which misparses).
- `priv` items/functions are visible across files of the same namespace/package (e.g.
  `unknown_image`, `scan_strings`, `u32_le`, `to_function_out` reused across files).
- `blood show --all <Symbol>` prints struct/source snippets; `blood map <pkg>` works with cached
  packages in `~/.cache/blood/v1/pkgs/<hash>` (readable source for MCP/TUI APIs).
- `std.sys.Fs.write(path, std.bytes.of_str(text))` writes bytes; `std.r#test.TempDir` exists
  for test temp dirs.
- `blood pkg lock` can report "package changed during the operation" if run while files are
  changing/parallel edits; rerun sequentially.
- When adding fields to shared MCP `Server`/TUI `UiState`, update all struct literals and tests;
  layouts/tab width assumptions at 60 cols are covered by TUI tests (compact tab labels needed
  after adding pane 8).
- `@derive(Eq, Show)` structs can `.clone()` in this codebase; `priv` lints require `@derive(Copy)`
  for value-only structs (`WasmSec`) and avoid namespace stutter (`SessionConfig`, not
  `McpConfig`).

## Parallel wave workflow (Herdr)

- Running inside Herdr (`HERDR_ENV=1`); waves can be parallelized into git worktree workspaces
  with their own opencode agents:
  `herdr worktree create --cwd /home/mike/projects/blood-cutter --branch ws/<id> --base main --path /home/mike/projects/blure-ws<id> --label "<label>" --no-focus`,
  then `herdr agent start <name> --kind opencode --pane <pane> -- --auto` and
  `herdr agent prompt <name> ...`.
- For conflict-free parallel waves, assign only NEW engine files + tests + brief (no shared
  engine/MCP/TUI/docs status edits); integrate by merging/cherry-picking worker commits onto
  `main`, then run full gate and update docs/handoff.
- Note: parallel subagents can hit OpenRouter monthly budget limits or be interrupted; always
  inspect partial files/tests and finish/fix them locally if a worker fails mid-wave. Recent
  batch succeeded via worktrees: IL VM, ELF notes, indirect call resolution, FLIRT `.pat`,
  classes/RTTI/vtables; earlier finished x86-32/demangler branches were also integrated.

## Reconnect protocol

1. Read this file, `docs/DECISIONS.md`, `docs/WORKSTREAMS.md`, relevant recent
   `docs/workstreams/WS-*.md`, and `docs/BLOOD_NOTES.md`. This session was wound down at user
   request; user will resume with build workflows (above).
2. Run gate (`blood check`, `blood lint`, `blood test`, build both binaries, both PTY scripts)
   to confirm baseline.
3. Pick the next Wave 2 workstream from the list above (write a brief if missing), implement
   code + tests + docs/status updates, commit with `[WS X.Y] ...`, push `origin main`.
4. Update this `handoff.md` after each batch of waves (current commit, test count, status,
   remaining work) and commit/push it so a reset loses nothing.
5. Continue without pausing unless genuinely blocked or the user says stop.

## Session milestone (2026-12-28, waves 1-24 complete)

- Gate: 1211 tests passing, show bleed clean, both binaries + both PTY + corpus check green.
- Big Wave 2 breadth landed: 24 parallel waves of engine modules (DWARF line/info/ranges/
  loclists/expr/lookup/str, ELF versioning/dynamic/hash/relr/TLS/GNU property/versioned
  symbols/reloc apply, PE detail/exports/delay/bound/TLS/load-config, Mach-O detail/bind/
  rebase/lazy-weak, WASM names/types, DEX code/try/debug/values/annotations/map/class_defs/
  header checksum, C++ RTTI/vtables/MSVC RTTI, x86 AVX/x87/SSE4/32-bit/flags/emulation,
  AArch64 FP/mem/bitfield/SIMD/system, ARM VFP/NEON/Thumb-2/Thumb-2 lift, MIPS/PPC/RISC-V
  BE/FP/system/RVC lifters, CFG/dataflow/stackvars/ABI/noreturn/switch tables/pseudocode,
  project v3 annotations, SSE framing, ptrace/launch/procfs debug package, TUI Graph/CFG/
  Annotations/Pseudo/Vtables panes + types/config/exports, 111 MCP tools).
- Remaining major (needs design/priority input before another big batch): live ptrace MCP/TUI
  integration (effect wiring/new flows), real decompiler structuring on top of pseudocode,
  remote SSE server streaming, themes/keymap runtime rendering, release 0.3.0 tag/scope,
  further exotic arch/format/path coverage and full upstream parity.

## Session milestone (2026-12-30, waves 25-26 complete)

- Gate: 1431 tests passing, 0 lint findings, both binaries built, both PTY scripts green,
  73-fixture corpus check (75/75), deterministic fuzz smoke (312 mutations), secret scan ok;
  MCP catalog now 134 tools.
- Wave 25-26 new engine/debug modules: `m6502`, `z80`, `rop`, `pdb`, `gdbstub`/`gdbclient`,
  `syscalls`, `heap`, `x86_asm` (extended), `x86_avx2`, `theme`/`keymap`, `decompile`,
  `type_recover`, `ihex`/`srec`, `basefind`, `macho_codesign`, `elf_debuglink`, `dotnet`,
  `java_class`, `elf_core`, `blure.debug/aarch64`.
- MCP additions: `emulate`, `eval_esil`, `list_abi`, `dex_class_defs`, `elf_symbol_hash`,
  `list_classes`, `dex_code_info`, `dex_debug_info`, `dex_try`, `dwarf_expr_eval`, and the
  `live_debug_*` ptrace family; `patch_bytes`/debug mutators annotated destructive.
- Remote transport: SSE (`Accept: text/event-stream`) one-shot responses on `POST /mcp`,
  session cap 64 + isolation checks; `GET /mcp` 405 (http package has no long-lived stream API).
- Remaining next work: wire new engine modules (6502/Z80, AVX2, rop, pdb, dotnet, java_class,
  elf_core, ihex/srec/basefind) into loaders/dispatch/MCP/TUI; decompiler MCP/TUI pane +
  further structuring/expressions; TUI debug panes (registers/stack/breakpoints/threads/
  backtrace/maps); AArch64 live backend/GDB transport wiring; plugins/Lua API; remote
  long-lived streaming when http supports it; release 0.3.0 scope/tag; further parity breadth.

## Session milestone (2026-12-30, wave 27 complete)

- Gate: 1479 tests passing, 0 lint findings, both binaries built, both PTY scripts green,
  73-fixture corpus check + fuzz smoke + secret scan ok; 146 MCP tools.
- Wave 27 landed: `Arch.M6502`/`Arch.Z80` dispatch + AVX2 decode fallback in `arch.blood`;
  `blure.mcp/tools_wave27.blood` 12 new tools; TUI Debug pane (`debug_pane.blood`) + live
  `:dbg` commands wired to `blure.debug`; `elf_be.blood` (BE ELF32/64), `m68k.blood`,
  `wasm_data.blood`, `plugins.blood` manifest/registry foundation.
- Next wave candidates: engine format/loader wiring for ELF BE/ihex/srec/m68k/WASM data/
  dotnet/java_class/elf_core; decompiler TUI pane + deeper structuring/expression/type passes;
  remote TUI debug RPC / GDB transport; release 0.3.0 bump/tag; more arch/format parity
  (e.g. AArch64 atomics, other formats) and plugin/Lua runtime.

## Session milestone (2026-12-30, waves 28-29 complete, v0.3.0 tagged)

- v0.3.0 tagged at `227cd11` (version bumped in all 5 packages + MCP identity; README/release
  notes updated).
- Wave 28 landed: loader dispatch for BE ELF/Java/IHEX/SREC/m68k; TUI structured decompiler
  pane (`:pseudo structured|flat`); GDB RSP transport buffer; AArch64 atomics decoder; Mach-O
  Objective-C metadata; typed decompiler locals/expression simplification; Rust legacy+v0
  demangler; Mach-O fat parser.
- Wave 29 landed post-tag: wave28 integration into MCP/dispatch; daemon `/rpc/debug/*`;
  DWARF CFI + Mach-O unwind parsers; 6502/Z80 lifters; plugin JSON/file loader; AVR decoder.
- Gate after wave 29: 1612 tests, 0 lint findings, 150 MCP tools, both PTYs/corpus/fuzz/secret
  scan green.
- Remaining next work: wire AVR/6502/Z80 lifters into emulation/MCP; remote TUI debug usage of
  `/rpc/debug/*`; more TUI parity (menus/overlays/plugin UI/debug stack/backtrace); deeper
  decompiler (non-x86, expressions); plugin Lua runtime; more arch/format coverage; 0.4.0
  release when ready.

## Session milestone (2026-12-30, wave 30 complete)

- Gate: 1676 tests, 0 lint findings, 152 MCP tools, 122/122 corpus checks, 480 fuzz
  mutations, both PTYs + secret scan green.
- Wave 30 landed: AVR arch dispatch; 6502/Z80 lifters in `emulate_any` + MCP
  `lift_instruction`; MCP `dwarf_cfi`/`macho_unwind`; TUI remote debug over `/rpc/debug/*`;
  m68k and AVR ESIL lifters; AArch64 structured decompiler (`decompile_aarch64.blood`);
  AArch64 crypto decoder (`aarch64_crypto.blood`); PE Rich parser (`pe_rich.blood`);
  corpus expanded to 20 fixtures/122 checks/480 fuzz mutations.
- Next: wire AArch64 decompiler + crypto dispatcher, m68k/AVR lifters into `emulate_any`/MCP;
  TUI AArch64 decompile pane; plugin Lua runtime; more parity coverage; 0.4.0 target.

## Session milestone (2026-12-30, wave 31 complete)

- Gate: 1732 tests, 0 lint findings, 153 MCP tools, corpus 122/122, fuzz_mcp_args (153 tools/
  939 calls/23 accepted/916 errors handled/alive), PTYs + secret scan green.
- Wave 31 landed: AArch64 crypto dispatch; m68k/AVR lifters in `emulate_any` + MCP
  `lift_instruction`; arch-aware MCP `decompile` (x86-64/AArch64); MCP `pe_rich`; TUI AArch64
  structured Pseudo pane + help/status polish; DWARF CFI evaluator/single-frame unwinder;
  RISC-V atomics decoder; function signature inference/renderer; PDB DBI module + CodeView
  symbol parser; x86-64 assembler SSE/AVX + misc forms; deterministic MCP malformed-arg fuzz
  smoke.
- Next wave candidates: wire `dwarf_unwind` into a backtrace helper/MCP; RISC-V atomics
  dispatch; plugin Lua/runtime + MCP/TUI plugin UI; more TUI parity (menus/overlays/stack/
  backtrace); decompiler expression/type depth; 0.4.0 target.

## Session milestone (2026-12-30, wave 32 complete, v0.4.0 tagged)

- Gate: 1772 tests, 0 lint findings, 155 MCP tools, corpus 122/122, parser fuzz 480, MCP arg
  fuzz 155 tools/952 calls/alive/state unchanged, both PTYs + secret scan green.
- Wave 32 landed: RISC-V atomics dispatch; MCP `pdb_symbols` + `function_signature`; TUI
  Plugins pane + `:plugin` commands; multi-frame DWARF CFI backtrace walker; x86-64
  data/string xref scanner; PDB TPI type stream parser; AArch64 ROP gadget search.
- Next priorities: wire backtrace/data_xrefs/pdb_types/rop_aarch64 into MCP/TUI; plugin Lua
  runtime; TUI menus/overlays/backtrace pane; deeper decompiler and format coverage; 0.5.0
  target.

## Session milestone (2026-12-30, wave 33 complete)

- Gate: 1841 tests, 0 lint findings, 159 MCP tools, corpus 122/122, parser fuzz 480, MCP arg
  fuzz 159 tools/979 calls/alive/state unchanged, both PTYs + secret scan green.
- Wave 33 landed: MCP wave32 tools; TUI analysis integration (signatures/data xrefs/debug
  backtrace); AArch64 dataflow; RISC-V decompiler; raw firmware builder/hints; AVX-512 EVEX
  subset; DEX class_data parser; SPARC decoder subset.
- Remaining priorities: dispatch wiring for new decoders (SPARC/AVX-512/raw firmware); TUI
  backtrace remote endpoint; plugin Lua runtime (pkg/lua not in this Blood version -> native
  plugin API only); broader rizin arch/format/analysis parity; 0.5.0 release.

## Session milestone (2026-12-30, wave 34 complete, v0.5.0 tagged)

- Gate: 1906 tests, 0 lint findings, 161 MCP tools, corpus 122/122, parser fuzz 480, MCP arg
  fuzz 161 tools/992 calls/alive/state unchanged, both PTYs + secret scan green.
- Wave 34 landed: SPARC dispatch/AVX-512 dispatch; MCP `firmware_hints`/`dex_class_data`;
  remote `/rpc/debug/backtrace` + `/rpc/data_xrefs` + TUI remote wiring; ARM/Thumb, MIPS and
  WASM pseudo-C decompilers; JVM bytecode disassembler; SPARC ESIL lifter; DWARF type parser.
- Next: wire remaining new engines into loader/MCP/TUI (raw firmware, DWARF types, JVM
  bytecode, decompilers) and continue rizin parity breadth (arches/formats/analysis).

## Session milestone (2026-12-30, wave 35 complete)

- Gate: 1959 tests, 0 lint findings, 164 MCP tools, corpus 122/122, parser fuzz 480, MCP arg
  fuzz 164 tools/1010 calls/alive/state unchanged, both PTYs + secret scan green.
- Wave 35 landed: MCP arch-aware decompile + `dwarf_types`/`java_disassemble`/
  `aarch64_dataflow`; TUI Pseudo pane extended to ARM/Thumb/MIPS/RISC-V/WASM; AArch64 mini
  assembler; 8051 decoder; PE certificate table parser; RISC-V dataflow; PPC structured
  decompiler.
- Next: plugin MCP management/runtime (Blood-native; pkg/lua unavailable in 0.0.25), PPC/WASM
  MCP/TUI decompile integration, 8051/SPARC/AVX-512 MCP dispatch exposure, broader rizin
  arch/format/analysis parity, more TUI panes/dialogs, 0.6.0 target.
