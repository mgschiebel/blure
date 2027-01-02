# Workstreams: fanned-out porting workflow

This repo is designed to be worked on by several contributors or opencode sessions in parallel.
Each unit of work is a **workstream** with a self-contained brief under `docs/workstreams/`, an
explicit file scope, and acceptance tests.

## How the fan-out works

1. **Pick a brief** from `docs/workstreams/` (wave tables below). If a feature has no brief yet,
   write one from the template and open an issue with the workstream template.
2. **One branch / worktree / agent session per workstream.**
   - Branch: `ws/<id>-<slug>`, e.g. `ws/1.3-x86-disasm`.
   - Commits: prefix `[WS 1.3]`.
3. **Respect file scope.** A brief lists the files/packages it owns. Shared interfaces
   (`packages/engine/types.blood`, `packages/engine/format.blood`, MCP catalog ownership,
   later `packages/protocol`) are frozen during a wave. If you need a contract change, make it
   small, update the docs (`docs/ARCHITECTURE.md`), and flag it in your PR/summary.
4. **Workstream done means:** code + tests in scope, `blood check` and `blood test` pass,
   both binaries still build (`blood build blure.mcp.main ...`, `blood build blure.tui.main ...`),
   and the summary states what was not tested / remaining risks.
5. **Integrator checkpoint** at the end of each wave: run the full gate, resolve interface
   drift, update the status table, and merge.

### Running an opencode subagent session

Start a session in a worktree of this repo with this prompt:

```
Read AGENTS.md, docs/BLOOD_NOTES.md, docs/ARCHITECTURE.md, and docs/WORKSTREAMS.md.
Then implement the workstream in docs/workstreams/<BRIEF>.md.
Stay within the brief's file scope. Run `blood check` and `blood test` and build both binaries
before finishing. Do not weaken existing tests. Report what you did not test and any risks.
```

Use one session per brief; do not point two sessions at the same files at the same time.
Put `export PATH="$HOME/.blood/bin:$PATH"` in the agent's environment (Blood 0.0.25).

## Status board

Update the Status column when claiming/finishing a brief. `TODO` → `DOING (owner)` → `REVIEW`
→ `DONE`.

### Wave 1 — Static analysis MVP (in progress)

| ID | Brief | Scope | Depends on | Status |
|---|---|---|---|---|
| WS-1.1 | `WS-1.1-elf64-metadata.md` | ELF64 deep metadata in `engine/bin` | — | DONE |
| WS-1.2 | `WS-1.2-pe-macho.md` | PE + Mach-O loaders in `engine/bin` | — | DONE |
| WS-1.3 | `WS-1.3-x86-64-disasm.md` | x86-64 disassembler in `engine/arch` | — | DONE |
| WS-1.4 | `WS-1.4-analysis.md` | Functions, blocks, xrefs in `engine/anal` | types.blood; decode API from WS-1.3 | DONE |
| WS-1.5 | `WS-1.5-mcp-analysis-tools.md` | MCP disasm/function/xref/search tools | engine types; can stub until 1.3/1.4 land | DONE |
| WS-1.6 | `WS-1.6-tui-panes.md` | TUI pane shell + lists/disasm/hexdump/console | engine types | DONE |

Wave 1 landed in `packages/engine/{bin,arch,anal,pe,macho,format}.blood`,
`packages/blure.mcp/tools*.blood` and `packages/blure.tui/app.blood` with 37 passing tests.
Wave 2 briefs below are the next fan-out.

Interface freezes for Wave 1:

- `packages/engine/types.blood` — existing types keep their names/fields; additions allowed.
- `packages/blure.mcp/catalog.blood` — owned by WS-1.5; other workstreams must not edit it.
- `packages/blure.tui/app.blood` — owned by WS-1.6.

### Wave 2 — Breadth and remote/daemon (planned)

Parallel after Wave 1 integration; briefs to be written:

- WS-2.1 x86-64 disassembler completeness — **PARTIAL DONE**: string/flag/system/I/O/moffs/
  segment/loop forms, common SSE/SSE2 subset, bit-scan/count (`bsf`/`bsr`/`tzcnt`/`lzcnt`/
  `popcnt`), double-shifts and conversions/shuffles in `packages/engine/arch.blood`; AVX/VEX,
  x87 and remaining SSE2/SSSE3/group forms remain. Brief: `WS-2.1-x86-64-completeness.md`.
- WS-2.2 AArch64 disassembler — **PARTIAL DONE**: common integer/branch/memory/system forms,
  STP/LDP, CSEL*, literal loads, sized/signed loads/stores, generic dispatch and analysis
  blocks/xrefs including ADR/ADRP data refs; full opcode map, post/pre-index single loads and
  SIMD/FP/atomics remain. Brief: `WS-2.2-aarch64-depth.md`.
- WS-2.3 ARM / Thumb, MIPS, RISC-V, PPC disassemblers — one workstream per architecture.
  **PARTIAL DONE**: RISC-V RV32I/RV64I+M (`packages/engine/riscv.blood`), ARM A32/Thumb
  common subsets (`packages/engine/arm.blood`, generic dispatch, ELF32 Thumb entry mapping,
  analysis blocks/xrefs), little-endian MIPS32/64 common (`packages/engine/mips.blood`) and
  little-endian PowerPC common (`packages/engine/ppc.blood`) and x86 32-bit common
  (`packages/engine/x8632.blood`) are in; full ARM/Thumb-2, big-endian targets and RVC
  compressed instructions remain. Briefs: `WS-2.3-riscv-decoder.md`,
  `WS-2.3-arm-thumb-decoder.md`, `WS-2.3-mips-decoder.md`, `WS-2.3-ppc-decoder.md`,
  `WS-2.3-x86-32-decoder.md`.
- WS-2.4 ELF32 + relocations/versioned symbols + dynamic linking details — **PARTIAL DONE**:
  little-endian ELF32 loader (sections/segments/symbols/strings/REL+RELA/needed/soname/interp)
  in `packages/engine/elf32.blood` and ELF note/build-id parsing (`packages/engine/elf_notes.blood`);
  DWARF v2-4 line-table parser (`packages/engine/dwarf.blood`), GNU symbol versioning parser
  (`packages/engine/elf_version.blood`) and DWARF line/info modules are in; big-endian and
  loader/MCP integration remain. Briefs:
  `WS-2.4-elf32-loader.md`, `WS-2.4-elf-notes.md`.
- WS-2.5 PE detail: imports/exports/resources/relocs/PDB; Mach-O detail: symbols/rebases/chained
  fixups; DEX/COFF/WASM loaders. **PARTIAL DONE**: WASM module loader
  (`packages/engine/wasm.blood`: sections, imports/exports, code offsets, start entry, strings),
  COFF object loader (`packages/engine/coff.blood`: sections/symbols/imports/relocs/strings) and
  DEX loader (`packages/engine/dex.blood`: string/type/method/class tables, method code symbols)
  and WASM bytecode decoder (`packages/engine/wasm_code.blood`, wired into `engine.disassemble`
  / TUI / MCP with function-body local-declaration skipping); Dalvik decoder and PE/Mach-O
  detail remain; PE debug/PDB/resource/base-reloc parsers (`packages/engine/pe_detail.blood`) and
  Mach-O export-trie/chained-fixups parsers (`packages/engine/macho_detail.blood`) landed in the
  parallel wave. Briefs: `WS-2.5-wasm-loader.md`,
  `WS-2.5-wasm-decoder.md`, `WS-2.5-coff-loader.md`, `WS-2.5-dex-loader.md`.
- WS-2.6 Analysis depth: variables, switch tables, calling conventions, noreturn, xref kinds.
  **PARTIAL DONE**: recursive-traversal functions/blocks/Call/Jump/CondJump xrefs work for
  x86-64/AArch64/ARM/Thumb/MIPS/PPC/RISC-V (`packages/engine/anal.blood`), plus x86-64
  RIP-relative GOT/PLT indirect call resolution (`packages/engine/resolve.blood`); switch
  tables, variables/types, calling conventions/noreturn and non-x86 indirect forms remain.
  Also landed: binary patching API (`packages/engine/patch.blood`: section-bounds-validated
  in-memory byte/u16/u32/u64 patches + `patched_copy`) with MCP `patch_bytes` (in-memory
  session only, capped at 4096 bytes) and call-graph utilities
  (`packages/engine/callgraph.blood`: build/callers/callees/reachable/SCC cycles). Briefs:
  `WS-2.6-analysis-arch-blocks.md`, `WS-2.6-indirect-call-resolution.md`,
  `WS-2.6-patch-api.md`, `WS-2.6-callgraph-utils.md`.
- WS-2.7 C type parser + types pane/tools. **PARTIAL DONE**: pure-Blood C type parser
  (`packages/engine/ctypes.blood`: structs/unions/enums/typedefs/pointers/arrays + LP64
  layout + malformed input errors), MCP `parse_type`/`list_types` session type store,
  `apply_type` address associations, and TUI Types pane (`9`, `:type <decl>`); richer C
  grammar and type persistence remain. Briefs: `WS-2.7-c-type-parser.md`,
  `WS-2.7-mcp-types-tools.md`, `WS-2.7-apply-type.md`, `WS-2.7-tui-types-pane.md`.
- WS-2.8 Classes/RTTI/vtables + demangling. **PARTIAL DONE**: pure-Blood Itanium C++
  demangler (`packages/engine/demangle.blood`, base36 subs/nested ctors/conversion ops),
  MCP `demangle` tool, and ELF C++ class/vtable/typeinfo extraction
  (`packages/engine/classes.blood`, incl. relocation-filled slots); RTTI hierarchy/method
  labels, Mach-O/PE C++, MCP/TUI class panes and deeper demangler gaps remain. Briefs:
  `WS-2.8-itanium-demangler.md`, `WS-2.8-2.9-mcp-integration.md`,
  `WS-2.8-classes-rtti-vtables.md`.
- WS-2.9 FLIRT/signatures, magic/inquiry, diffing. **PARTIAL DONE**: pure-Blood file
  magic/inquiry (`packages/engine/magic.blood`: ELF/PE/Mach-O/COFF/DEX/WASM/archives/images/
  docs/scripts + Mach-O endian fix), bounded binary diff (`packages/engine/diff.blood`) and
  MCP `inquiry`/`diff_file`/`search_signature` tools, FLIRT-style wildcard/nibble signature
  parsing/matching (`packages/engine/sign.blood`) and IDA `.pat` text parser/matcher
  (`packages/engine/flirt.blood`); binary `.sig` formats, CRC verification and TUI integration
  remain. Briefs: `WS-2.9-magic-inquiry.md`, `WS-2.9-binary-diff.md`,
  `WS-2.9-signature-matching.md`, `WS-2.9-flirt-pat.md`, `WS-2.8-2.9-mcp-integration.md`.
- WS-2.10 IL/ESIL or RzIL VM + emulation + syscalls. **PARTIAL DONE**: pure-Blood
  ESIL-style stack VM (`packages/engine/il.blood`: regs/memory/stack/arithmetic/bitwise/shifts/
  comparisons/flags/conditional blocks + caps/malformed errors); per-arch lifters, alias
  widths, syscalls, emulation integration and MCP/TUI wiring remain. Brief:
  `WS-2.10-esil-vm.md`.
- WS-2.11 `packages/protocol`: backend-neutral DTOs + dispatcher shared by MCP/daemon/TUI.
  **DONE** (`packages/protocol`, snapshot conversion, JSON roundtrip tests).
- WS-2.12 Remote transports: `blure-mcp --listen` (TLS HTTP MCP `/mcp` + daemon `/rpc/*`);
  bearer auth; auto-generated or supplied TLS certs; TUI `--connect URL --token --ca`.
  **DONE (first slice)** — 14-check headless script `scripts/verify_remote_pty.py`; SSE
  streaming and persistent handshake sessions beyond single-request HTTP remain for follow-up.
- WS-2.13 TUI panes: functions/strings/imports/exports/search/graph/console/menus/overlays;
  themes/keymap/config. **PARTIAL DONE**: console `search [text]`/`find` filter for Strings pane
  with match count/clear/jump, plus RISC-V arch display support; **PARTIAL DONE** xrefs pane
  (`8`, incoming xrefs + Enter jump, `/rpc/xrefs`); graph/decompiler panes and themes/config
  remain. Briefs: `WS-2.13-tui-search.md`, `WS-2.13-tui-xrefs-pane.md`.
- WS-2.14 Command engine — **PARTIAL DONE**: Blood-native TUI console parser/evaluator (`:seek`, `:pane`, `:entry`, `:help`, `:quit`, Tab cycling) in `packages/blure.tui/command.blood`; richer engine command surface remains.
- WS-2.15 Project format save/load, config system. **PARTIAL DONE**: native JSON project v1
  (path + seek) via MCP `save_project`/`load_project`, and per-session MCP config
  (`get_config`/`set_config` for default disassembly/hexdump/read sizes); annotations/TUI
  project commands/persisted config files/theme/layout remain. Briefs:
  `WS-2.15-project-save-load.md`, `WS-2.15-config-system.md`.
- WS-2.16 MCP resources/prompts — **DONE**: static `blure://session/info`,
  `blure://binary/{snapshot,functions,relocs}` resources and `triage`/`explain_function`/
  `find_strings` prompts over stdio + HTTP. Brief: `WS-2.16-mcp-resources-prompts.md`.

### Wave 25 — Engine breadth, MCP coverage, corpus/fuzz, decompiler & TUI theme/keymap (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-25.1 | `WS-25.1-m6502-decoder.md` | MOS 6502 decoder (`engine/m6502.blood`) | DONE |
| WS-25.2 | `WS-25.2-rop-gadgets.md` | x86-64 ROP gadget search (`engine/rop.blood`) | DONE |
| WS-25.3 | `WS-25.3-pdb-parser.md` | PDB/MSF 7.0 parser (`engine/pdb.blood`) | DONE |
| WS-25.4 | `WS-25.4-gdb-remote-protocol.md` | GDB RSP packet codec (`engine/gdbstub.blood`) | DONE |
| WS-25.5 | `WS-25.5-syscall-tables.md` | Linux syscall tables + instruction helpers (`engine/syscalls.blood`) | DONE |
| WS-25.6 | `WS-25.6-heap-chunks.md` | glibc heap chunk walker + safe-linking (`engine/heap.blood`) | DONE |
| WS-25.7 | `WS-25.7-x86-assembler.md` | x86-64 mini assembler (`engine/x86_asm.blood`) | DONE |
| WS-25.8 | `WS-25.8-mcp-coverage.md` | 10 more MCP tools + destructive annotations (`blure.mcp/tools_more.blood`) | DONE |
| WS-25.9 | `WS-25.9-corpus-fuzz.md` | 73-fixture deterministic corpus, deeper checks, fuzz smoke + CI | DONE |
| WS-25.10 | `WS-25.10-decompile-structuring.md` | structured x86-64 pseudo-C control flow (`engine/decompile.blood`) | DONE |
| WS-25.11 | `WS-25.11-tui-theme-keymap.md` | runtime themes/keymaps + `:theme`/`:keymap` (`engine/{theme,keymap}.blood`, TUI) | DONE |

### Wave 26 — Firmware/format breadth, debugger wire/MCP/primitives, decompiler types, asm/AVX2 (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-26.1 | `WS-26.1-aarch64-debug-backend.md` | AArch64 debug primitives/reg layout (`blure.debug/aarch64.blood`) | DONE |
| WS-26.2 | `WS-26.2-type-recovery.md` | x86-64 type/expression recovery (`engine/type_recover.blood`) | DONE |
| WS-26.3 | `WS-26.3-firmware-hex-formats.md` | Intel HEX + S-record parsers (`engine/{ihex,srec}.blood`) | DONE |
| WS-26.4 | `WS-26.4-basefind-qword.md` | raw dump base/pointer scan (`engine/basefind.blood`) | DONE |
| WS-26.5 | `WS-26.5-macho-codesign.md` | Mach-O code signature superblob parser (`engine/macho_codesign.blood`) | DONE |
| WS-26.6 | `WS-26.6-gdb-remote-client.md` | GDB RSP client state machine (`engine/gdbclient.blood`) | DONE |
| WS-26.7 | `WS-26.7-elf-debuglink.md` | ELF debuglink/altlink/CRC32 helpers (`engine/elf_debuglink.blood`) | DONE |
| WS-26.8 | `WS-26.8-x86-asm-expand.md` | memory operands + more x86-64 asm forms (`engine/x86_asm.blood`) | DONE |
| WS-26.9 | `WS-26.9-x86-avx2.md` | AVX2/BMI1/BMI2 VEX decoder (`engine/x86_avx2.blood`) | DONE |
| WS-26.10 | `WS-26.10-remote-sse.md` | SSE POST responses, session cap/isolation, remote checks | DONE |
| WS-26.11 | `WS-26.11-live-ptrace-mcp.md` | `live_debug_*` ptrace tools in MCP (launch/attach/step/regs/mem/bp) | DONE |
| WS-26.12 | `WS-26.12-dotnet-metadata.md` | .NET/CLR metadata parser (`engine/dotnet.blood`) | DONE |
| WS-26.13 | `WS-26.13-java-class.md` | Java class file parser (`engine/java_class.blood`) | DONE |
| WS-26.14 | `WS-26.14-z80-decoder.md` | Z80 disassembler (`engine/z80.blood`) | DONE |
| WS-26.15 | `WS-26.15-elf-core-notes.md` | ELF core note parser (`engine/elf_core.blood`) | DONE |

### Wave 27 — Dispatch/MCP/TUI integration, ELF BE, m68k, WASM data, plugin registry (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-27.1 | `WS-27.1-engine-dispatch.md` | `Arch.M6502`/`Arch.Z80` + dispatch/analysis, AVX2 fallback (`engine/{types,arch,anal,abi}.blood`) | DONE |
| WS-27.2 | `WS-27.2-mcp-wave26-tools.md` | 12 MCP tools: decompile, search_rop, assemble, pdb_info, parse_ihex/srec, java_class_info, dotnet_info, macho_codesign, elf_debuglink, elf_core, basefind | DONE |
| WS-27.3 | `WS-27.3-tui-debug-pane.md` | TUI Debug pane + live `:dbg` launch/attach/step/continue/bp/mem commands (`blure.tui/debug_pane.blood`) | DONE |
| WS-27.4 | `WS-27.4-elf-big-endian.md` | big-endian ELF32/ELF64 loader (`engine/elf_be.blood`) | DONE |
| WS-27.5 | `WS-27.5-m68k-decoder.md` | Motorola 68000 disassembler (`engine/m68k.blood`) | DONE |
| WS-27.6 | `WS-27.6-wasm-data.md` | WASM data/element/global/memory/table sections (`engine/wasm_data.blood`) | DONE |
| WS-27.7 | `WS-27.7-plugin-registry.md` | plugin manifest/registry model (`engine/plugins.blood`) | DONE |

### Wave 28 — Loader wiring, TUI decompile pane, GDB transport, AArch64 atomics, ObjC, typed decompile, Rust demangle, Mach-O fat (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-28.1 | `WS-28.1-format-loader-wiring.md` | ELF BE / Java class / IHEX + SREC detection in `Image.from_bytes`, `Arch.M68k` dispatch, magic updates | DONE |
| WS-28.2 | `WS-28.2-tui-decompile-pane.md` | TUI Pseudo pane uses structured decompiler + flat fallback, `:pseudo structured\|flat` | DONE |
| WS-28.3 | `WS-28.3-gdb-transport-buffer.md` | chunked GDB RSP transport buffer + ack/NAK retransmit (`engine/gdb_transport.blood`) | DONE |
| WS-28.4 | `WS-28.4-aarch64-atomics.md` | AArch64 exclusives/LSE atomics decoder (`engine/aarch64_atomics.blood`) | DONE |
| WS-28.5 | `WS-28.5-macho-objc.md` | Mach-O Objective-C class metadata parser (`engine/macho_objc.blood`) | DONE |
| WS-28.6 | `WS-28.6-decompile-typed-expr.md` | typed locals/params/return hints + expression simplification in decompiler | DONE |
| WS-28.7 | `WS-28.7-rust-demangler.md` | Rust legacy + v0 symbol demangler (`engine/rust_demangle.blood`) | DONE |
| WS-28.8 | `WS-28.8-macho-fat-parser.md` | Mach-O fat32/fat64 parser + slice selection (`engine/macho_fat.blood`) | DONE |

### Wave 29 — Wave 28 dispatch/MCP integration, daemon debug RPC, DWARF CFI, Mach-O unwind, 6502/Z80 lifters, plugin JSON, AVR (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-29.1 | `WS-29.1-wave28-integration.md` | AArch64 atomics dispatch; MCP `demangle_rust`, `wasm_sections`, `macho_fat`, `list_objc_classes` | DONE |
| WS-29.2 | `WS-29.2-debug-rpc.md` | `/rpc/debug/*` daemon endpoints + protocol DTOs (`protocol/debug.blood`) | DONE |
| WS-29.3 | `WS-29.3-dwarf-cfi.md` | DWARF CFI `.eh_frame`/`.debug_frame` parser (`engine/dwarf_cfi.blood`) | DONE |
| WS-29.4 | `WS-29.4-macho-unwind.md` | Mach-O compact unwind `__unwind_info` parser (`engine/macho_unwind.blood`) | DONE |
| WS-29.5 | `WS-29.5-m6502-lift.md` | MOS 6502 → ESIL lifter (`engine/m6502_lift.blood`) | DONE |
| WS-29.6 | `WS-29.6-z80-lift.md` | Z80 → ESIL lifter (`engine/z80_lift.blood`) | DONE |
| WS-29.7 | `WS-29.7-plugin-json.md` | plugin manifest JSON/file/registry loader (`engine/plugin_io.blood`) | DONE |
| WS-29.8 | `WS-29.8-avr-decoder.md` | AVR disassembler (`engine/avr.blood`) | DONE |

### Wave 30 — Integration II, TUI remote debug, m68k/AVR lifters, AArch64 decompile/crypto, PE Rich, corpus expansion (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-30.1 | `WS-30.1-integration-ii.md` | `Arch.Avr` dispatch/ABI; 6502/Z80 lift+emulate; MCP `dwarf_cfi`, `macho_unwind` (152 tools) | DONE |
| WS-30.2 | `WS-30.2-tui-remote-debug.md` | TUI remote Debug pane/`:dbg` over `/rpc/debug/*` + remote checks | DONE |
| WS-30.3 | `WS-30.3-m68k-lift.md` | Motorola 68000 → ESIL lifter (`engine/m68k_lift.blood`) | DONE |
| WS-30.4 | `WS-30.4-avr-lift.md` | AVR → ESIL lifter (`engine/avr_lift.blood`) | DONE |
| WS-30.5 | `WS-30.5-decompile-aarch64.md` | AArch64 structured pseudo-C decompiler (`engine/decompile_aarch64.blood`) | DONE |
| WS-30.6 | `WS-30.6-aarch64-crypto.md` | AArch64 crypto (AES/SHA/PMULL/CRC32) decoder (`engine/aarch64_crypto.blood`) | DONE |
| WS-30.7 | `WS-30.7-pe-rich-header.md` | PE Rich header parser (`engine/pe_rich.blood`) | DONE |
| WS-30.8 | `WS-30.8-corpus-new-formats.md` | corpus 122 checks/20 fixtures, 480 fuzz mutations incl. new formats | DONE |

### Wave 31 — Integration III, TUI AArch64 decompile, DWARF unwind, RISC-V atomics, function signatures, PDB symbols, x86 asm depth, MCP arg fuzz (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-31.1 | `WS-31.1-integration-iii.md` | AArch64 crypto dispatch, m68k/AVR emulation+lift, arch-aware MCP `decompile`, `pe_rich` (153 tools) | DONE |
| WS-31.2 | `WS-31.2-tui-aarch64-decompile.md` | TUI Pseudo pane AArch64 structured decompile + help/status polish | DONE |
| WS-31.3 | `WS-31.3-dwarf-unwind.md` | DWARF CFI evaluator + single-frame unwinder (`engine/dwarf_unwind.blood`) | DONE |
| WS-31.4 | `WS-31.4-riscv-atomics.md` | RISC-V A-extension atomics decoder (`engine/riscv_atomics.blood`) | DONE |
| WS-31.5 | `WS-31.5-function-signatures.md` | function signature inference/renderer (`engine/func_signature.blood`) | DONE |
| WS-31.6 | `WS-31.6-pdb-symbols.md` | PDB DBI module + CodeView symbol parser (`engine/pdb_symbols.blood`) | DONE |
| WS-31.7 | `WS-31.7-x86-assembler-depth.md` | x86-64 assembler SSE/AVX + misc forms | DONE |
| WS-31.8 | `WS-31.8-mcp-fuzz-args.md` | deterministic MCP malformed-arg fuzz smoke (`tests/fuzz_mcp_args.py`, 153 tools/939 calls) | DONE |

### Wave 32 — Integration IV, TUI plugin pane, multi-frame unwind, data xrefs, PDB TPI types, AArch64 ROP (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-32.1 | `WS-32.1-integration-iv.md` | RISC-V atomics dispatch; MCP `pdb_symbols`, `function_signature` (155 tools) | DONE |
| WS-32.2 | `WS-32.2-tui-plugin-pane.md` | TUI Plugins pane + `:plugin` commands (`plugins_pane.blood`) | DONE |
| WS-32.3 | `WS-32.3-multiframe-unwind.md` | multi-frame DWARF CFI backtrace walker (`engine/backtrace.blood`) | DONE |
| WS-32.4 | `WS-32.4-data-xrefs.md` | x86-64 data/string xref scanner (`engine/data_xrefs.blood`) | DONE |
| WS-32.5 | `WS-32.5-pdb-types.md` | PDB TPI type stream parser (`engine/pdb_types.blood`) | DONE |
| WS-32.6 | `WS-32.6-rop-aarch64.md` | AArch64 ROP gadget search (`engine/rop_aarch64.blood`) | DONE |

### Wave 33 — Wave 32 MCP/TUI integration, AArch64 dataflow, RISC-V decompiler, raw firmware, AVX-512, DEX class data, SPARC (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-33.1 | `WS-33.1-mcp-wave32-tools.md` | MCP `list_data_xrefs`, `pdb_types`, `search_rop_aarch64`, `backtrace` (159 tools) | DONE |
| WS-33.2 | `WS-33.2-tui-analysis-integration.md` | TUI function signatures, Xrefs data mode, `:dbg bt` display | DONE |
| WS-33.3 | `WS-33.3-dataflow-aarch64.md` | AArch64 def/use + liveness dataflow (`engine/dataflow_aarch64.blood`) | DONE |
| WS-33.4 | `WS-33.4-decompile-riscv.md` | RISC-V structured pseudo-C decompiler (`engine/decompile_riscv.blood`) | DONE |
| WS-33.5 | `WS-33.5-raw-firmware.md` | raw firmware image builder + arch hints (`engine/raw_firmware.blood`) | DONE |
| WS-33.6 | `WS-33.6-x86-avx512.md` | EVEX/AVX-512 decoder subset (`engine/x86_avx512.blood`) | DONE |
| WS-33.7 | `WS-33.7-dex-class-data.md` | DEX class_data_item parser (`engine/dex_class_data.blood`) | DONE |
| WS-33.8 | `WS-33.8-sparc-decoder.md` | SPARC V8/V9 disassembler subset (`engine/sparc.blood`) | DONE |

### Wave 34 — Integration V, remote backtrace/xrefs, ARM/MIPS decompilers, JVM bytecode, SPARC lift, WASM decompile, DWARF types (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-34.1 | `WS-34.1-integration-v.md` | SPARC dispatch, AVX-512 fallback; MCP `firmware_hints`, `dex_class_data` (161 tools) | DONE |
| WS-34.2 | `WS-34.2-remote-backtrace-xrefs.md` | `/rpc/debug/backtrace` + `/rpc/data_xrefs` + TUI remote `:dbg bt`/data xrefs | DONE |
| WS-34.3 | `WS-34.3-decompile-arm.md` | ARM/Thumb structured pseudo-C decompiler (`engine/decompile_arm.blood`) | DONE |
| WS-34.4 | `WS-34.4-decompile-mips.md` | MIPS structured pseudo-C decompiler (`engine/decompile_mips.blood`) | DONE |
| WS-34.5 | `WS-34.5-java-bytecode.md` | JVM bytecode disassembler (`engine/java_code.blood`) | DONE |
| WS-34.6 | `WS-34.6-sparc-lift.md` | SPARC → ESIL lifter (`engine/sparc_lift.blood`) | DONE |
| WS-34.7 | `WS-34.7-wasm-decompile.md` | WASM function pseudo-C decompiler (`engine/wasm_decompile.blood`) | DONE |
| WS-34.8 | `WS-34.8-dwarf-types.md` | DWARF type DIE parser (`engine/dwarf_types.blood`) | DONE |

### Wave 35 — MCP/TUI multi-arch decompiler integration, AArch64 assembler, 8051, PE certs, RISC-V dataflow, PPC decompiler (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-35.1 | `WS-35.1-mcp-wave34-integration.md` | arch-aware MCP `decompile` + `dwarf_types`, `java_disassemble`, `aarch64_dataflow` (164 tools) | DONE |
| WS-35.2 | `WS-35.2-tui-multi-decompile.md` | TUI Pseudo pane for ARM/Thumb/MIPS/RISC-V/WASM | DONE |
| WS-35.3 | `WS-35.3-aarch64-assembler.md` | AArch64 mini assembler (`engine/aarch64_asm.blood`) | DONE |
| WS-35.4 | `WS-35.4-8051-decoder.md` | Intel 8051 disassembler (`engine/mcs51.blood`) | DONE |
| WS-35.5 | `WS-35.5-pe-certificate-table.md` | PE attribute certificate table parser (`engine/pe_cert.blood`) | DONE |
| WS-35.6 | `WS-35.6-dataflow-riscv.md` | RISC-V dataflow/liveness analysis (`engine/dataflow_riscv.blood`) | DONE |
| WS-35.7 | `WS-35.7-decompile-ppc.md` | PowerPC structured pseudo-C decompiler (`engine/decompile_ppc.blood`) | DONE |

### Wave 36 — Backlog integration, Phase 2 breadth batch A (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-36.1 | `WS-36.1-engine-integration-8051.md` | `Arch.Mcs51` (8051) dispatch/analysis/ABI (`engine/{types,arch,anal,abi}.blood`) | DONE |
| WS-36.2 | `WS-36.2-mcp-integration-backlog.md` | MCP `pe_cert`, PPC decompile, `riscv_dataflow`, `assemble_aarch64`, plugin tools, `open_raw` (174 tools) | DONE |
| WS-36.3 | `WS-36.3-tui-integration-backlog.md` | TUI PPC Pseudo, DWARF types/Dataflow panes, JVM `:method` disassembly, `:pecert`, `--raw` CLI | DONE |
| WS-36.4 | `WS-36.4-sh-decoder.md` | SuperH SH-2/SH-4 disassembler (`engine/sh.blood`) | DONE |
| WS-36.5 | `WS-36.5-v850-decoder.md` | NEC V850 disassembler (`engine/v850.blood`) | DONE |
| WS-36.6 | `WS-36.6-s390-decoder.md` | IBM S390/S390x disassembler (`engine/s390.blood`) | DONE |
| WS-36.7 | `WS-36.7-xap-decoder.md` | XAP disassembler (`engine/xap.blood`) | DONE |
| WS-36.8 | `WS-36.8-msp430-decoder.md` | TI MSP430 disassembler (`engine/msp430.blood`) | DONE |
| WS-36.9 | `WS-36.9-gb-decoder.md` | Game Boy LR35902 disassembler (`engine/gb.blood`) | DONE |
| WS-36.10 | `WS-36.10-riscv-assembler.md` | RISC-V RV32/RV64 mini assembler (`engine/riscv_asm.blood`) | DONE |
| WS-36.11 | `WS-36.11-mips-assembler.md` | MIPS mini assembler (`engine/mips_asm.blood`) | DONE |
| WS-36.12 | `WS-36.12-rom-format-loader.md` | ROM/cartridge header parser + image builder (`engine/rom.blood`) | DONE |
| WS-36.13 | `WS-36.13-dotnet-cil.md` | .NET CIL bytecode disassembler (`engine/cil.blood`) | DONE |
| WS-36.14 | `WS-36.14-multiarch-data-xrefs.md` | Multi-arch data/string xref scanner (`engine/data_xrefs_multi.blood`) | DONE |
| WS-36.15 | `WS-36.15-decompile-x86-quality.md` | x86-64 decompiler expressions/casts/calls/switches (`decompile_expr.blood`) | DONE |
| WS-36.16 | `WS-36.16-ssa-ir.md` | SSA-style IR construction, phi placement, verify/rename (`engine/ssa.blood`) | DONE |

### Wave 37 — Integration II, Phase 2 breadth batch B (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-37.1 | `WS-37.1-engine-integration-ii.md` | Dispatch for SH/V850/S390/XAP/MSP430/Game Boy (`engine/{types,arch,anal,abi}.blood`) | DONE |
| WS-37.2 | `WS-37.2-mcp-integration-ii.md` | MCP `open_rom`, `cil_disassemble`, `ssa`, `assemble_riscv`/`assemble_mips`, multi-arch `list_data_xrefs` (179 tools) | DONE |
| WS-37.3 | `WS-37.3-tui-integration-ii.md` | TUI Segments/Relocs/Resources panes, `:open`, `:search bytes`, `:config set` | DONE |
| WS-37.4 | `WS-37.4-arm-assembler.md` | ARM/Thumb mini assembler (`engine/arm_asm.blood`) | DONE |
| WS-37.5 | `WS-37.5-ppc-assembler.md` | PowerPC mini assembler (`engine/ppc_asm.blood`) | DONE |
| WS-37.6 | `WS-37.6-sparc-assembler.md` | SPARC mini assembler (`engine/sparc_asm.blood`) | DONE |
| WS-37.7 | `WS-37.7-calling-convention-recovery.md` | Calling-convention/arg-usage recovery (`engine/calling_conv.blood`) | DONE |
| WS-37.8 | `WS-37.8-struct-recovery.md` | Aggregate/struct layout recovery (`engine/struct_recover.blood`) | DONE |
| WS-37.9 | `WS-37.9-hashes-entropy.md` | Hashes/checksums/entropy module (`engine/hashes.blood`) | DONE |
| WS-37.10 | `WS-37.10-archive-extract.md` | ar + stored ZIP member extraction (`engine/archive.blood`) | DONE |
| WS-37.11 | `WS-37.11-decompile-aarch64-quality.md` | AArch64 decompiler expression/type/call quality (`decompile_aarch64_expr.blood`) | DONE |
| WS-37.12 | `WS-37.12-decompile-riscv-quality.md` | RISC-V decompiler expression/width/call quality (`decompile_riscv_expr.blood`) | DONE |
| WS-37.13 | `WS-37.13-decompile-sparc.md` | SPARC structured pseudo-C decompiler (`engine/decompile_sparc.blood`) | DONE |
| WS-37.14 | `WS-37.14-rop-multiarch.md` | Multi-arch ROP gadget search ARM/Thumb/MIPS/RISC-V/PPC (`engine/rop_multi.blood`) | DONE |
| WS-37.15 | `WS-37.15-x86-sse-groups.md` | x86 SSE/SSSE3/SSE4 group decoder module (`engine/x86_sse_groups.blood`) | DONE |
| WS-37.16 | `WS-37.16-aarch64-sve-sme.md` | AArch64 SVE/SME decoder subset module (`engine/aarch64_sve.blood`) | DONE |

### Wave 38 — Integration III, Phase 2 breadth batch C (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-38.1 | `WS-38.1-engine-integration-iii.md` | x86 SSE-group and AArch64 SVE decode fallbacks (`engine/arch.blood`) | DONE |
| WS-38.2 | `WS-38.2-mcp-integration-iii.md` | MCP calling-convention, struct, hash, archive-extract, multi-ROP, ARM/Thumb/PPC/SPARC asm, SPARC decompile, open_raw extensions (188 tools) | DONE |
| WS-38.3 | `WS-38.3-tui-integration-iii.md` | TUI SPARC Pseudo, Structs/Callconv panes, `:hash` | DONE |
| WS-38.4 | `WS-38.4-i8080-decoder.md` | Intel 8080 disassembler (`engine/i8080.blood`) | DONE |
| WS-38.5 | `WS-38.5-h8300-decoder.md` | H8/300H disassembler (`engine/h8300.blood`) | DONE |
| WS-38.6 | `WS-38.6-m6809-decoder.md` | Motorola 6809 disassembler (`engine/m6809.blood`) | DONE |
| WS-38.7 | `WS-38.7-v810-decoder.md` | NEC V810 disassembler (`engine/v810.blood`) | DONE |
| WS-38.8 | `WS-38.8-spc700-decoder.md` | SNES SPC700 disassembler (`engine/spc700.blood`) | DONE |
| WS-38.9 | `WS-38.9-6502-assembler.md` | MOS 6502 mini assembler (`engine/m6502_asm.blood`) | DONE |
| WS-38.10 | `WS-38.10-z80-assembler.md` | Z80 mini assembler (`engine/z80_asm.blood`) | DONE |
| WS-38.11 | `WS-38.11-pdb-c13-lines.md` | PDB C13 line/source info parser (`engine/pdb_lines.blood`) | DONE |
| WS-38.12 | `WS-38.12-ctype-parser-depth.md` | C type parser declarators/function pointers/enums/multi-declarators (`ctypes.blood`) | DONE |
| WS-38.13 | `WS-38.13-decompile-arm-quality.md` | ARM/Thumb decompiler expression/width/call quality (`decompile_arm_expr.blood`) | DONE |
| WS-38.14 | `WS-38.14-decompile-mips-quality.md` | MIPS decompiler expression/width/call/delay-slot quality (`decompile_mips_expr.blood`) | DONE |
| WS-38.15 | `WS-38.15-decompile-ppc-quality.md` | PowerPC decompiler expression/type/call quality (`decompile_ppc_expr.blood`) | DONE |
| WS-38.16 | `WS-38.16-decompile-m68k.md` | Motorola 68000 structured pseudo-C decompiler (`engine/decompile_m68k.blood`) | DONE |

### Wave 39 — Integration IV, Phase 2 breadth batch D (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-39.1 | `WS-39.1-engine-integration-iv.md` | Dispatch for I8080/H8/300H/6809/V810/SPC700 (`engine/{types,arch,anal,abi}.blood`) | DONE |
| WS-39.2 | `WS-39.2-mcp-integration-iv.md` | MCP `pdb_lines`, `assemble_6502`/`assemble_z80`, M68K decompile dispatch, `open_raw` new archs (191 tools) | DONE |
| WS-39.3 | `WS-39.3-tui-integration-iv.md` | TUI M68K Pseudo, `:pdb` summary, `--raw` new arch names | DONE |
| WS-39.4 | `WS-39.4-rl78-decoder.md` | Renesas RL78 disassembler (`engine/rl78.blood`) | DONE |
| WS-39.5 | `WS-39.5-h8500-decoder.md` | Renesas H8/500 disassembler (`engine/h8500.blood`) | DONE |
| WS-39.6 | `WS-39.6-mcs96-decoder.md` | Intel MCS-96/8096 disassembler (`engine/mcs96.blood`) | DONE |
| WS-39.7 | `WS-39.7-or1k-decoder.md` | OpenRISC 1000 disassembler (`engine/or1k.blood`) | DONE |
| WS-39.8 | `WS-39.8-loongarch-decoder.md` | LoongArch disassembler subset (`engine/loongarch.blood`) | DONE |
| WS-39.9 | `WS-39.9-xtensa-decoder.md` | Xtensa disassembler subset (`engine/xtensa.blood`) | DONE |
| WS-39.10 | `WS-39.10-65816-decoder.md` | WDC 65816 disassembler (`engine/m65816.blood`) | DONE |
| WS-39.11 | `WS-39.11-m6800-decoder.md` | Motorola 6800 disassembler (`engine/m6800.blood`) | DONE |
| WS-39.12 | `WS-39.12-mcs51-lift.md` | Intel 8051 → ESIL lifter (`engine/mcs51_lift.blood`) | DONE |
| WS-39.13 | `WS-39.13-gb-lift.md` | Game Boy LR35902 → ESIL lifter (`engine/gb_lift.blood`) | DONE |
| WS-39.14 | `WS-39.14-sh-lift.md` | SuperH → ESIL lifter (`engine/sh_lift.blood`) | DONE |
| WS-39.15 | `WS-39.15-msp430-lift.md` | MSP430 → ESIL lifter (`engine/msp430_lift.blood`) | DONE |
| WS-39.16 | `WS-39.16-xap-lift.md` | XAP → ESIL lifter (`engine/xap_lift.blood`) | DONE |

### Wave 40 — Integration V, full lifter coverage, PDB lines pane (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-40.1 | `WS-40.1-engine-integration-v.md` | Dispatch for RL78/H8/500/MCS-96/OR1K/LoongArch/Xtensa/65816/6800 (`engine/{types,arch,anal,abi}.blood`) | DONE |
| WS-40.2 | `WS-40.2-lift-integration-v.md` | SPARC/8051/Game Boy/SuperH/MSP430/XAP lifters in `emulate_any` | DONE |
| WS-40.3 | `WS-40.3-i8080-h8300-lift.md` | Intel 8080 + H8/300H ESIL lifters (`i8080_lift`, `h8300_lift`) + lint cleanup | DONE |
| WS-40.4 | `WS-40.4-m6809-v810-spc700-lift.md` | 6809/V810/SPC700 ESIL lifters | DONE |
| WS-40.5 | `WS-40.5-m6800-m65816-lift.md` | Motorola 6800 + WDC 65816 ESIL lifters | DONE |
| WS-40.6 | `WS-40.6-rl78-h8500-lift.md` | RL78 + H8/500 ESIL lifters | DONE |
| WS-40.7 | `WS-40.7-mcs96-or1k-lift.md` | MCS-96 + OpenRISC 1000 ESIL lifters | DONE |
| WS-40.8 | `WS-40.8-loongarch-xtensa-lift.md` | LoongArch + Xtensa ESIL lifters | DONE |
| WS-40.9 | `WS-40.9-mcp-integration-v.md` | MCP `lift_instruction` for all lifters, catalog descriptions, `open_raw` new archs (191 tools) | DONE |
| WS-40.10 | `WS-40.10-tui-integration-v.md` | TUI `--raw` new archs, bounded PDB lines pane + `:pdb`/`:pdblines` | DONE |
| WS-40.11 | `WS-40.11-emulate-new-archs.md` | 13 new archs wired into `emulate_any` | DONE |

### Wave 41 — Phase 2 breadth batch E (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-41.1 | `WS-41.1-chip8-decoder.md` | CHIP-8/SCHIP disassembler (`engine/chip8.blood`) | DONE |
| WS-41.2 | `WS-41.2-i4004-decoder.md` | Intel 4004 disassembler (`engine/i4004.blood`) | DONE |
| WS-41.3 | `WS-41.3-ebpf-decoder.md` | eBPF/eBPF-BE disassembler (`engine/ebpf.blood`) | DONE |
| WS-41.4 | `WS-41.4-alpha-decoder.md` | DEC Alpha disassembler (`engine/alpha.blood`) | DONE |
| WS-41.5 | `WS-41.5-rx-decoder.md` | Renesas RX disassembler (`engine/rx.blood`) | DONE |
| WS-41.6 | `WS-41.6-propeller-decoder.md` | Parallax Propeller P1 disassembler (`engine/propeller.blood`) | DONE |
| WS-41.7 | `WS-41.7-mcore-decoder.md` | Motorola M*CORE disassembler (`engine/mcore.blood`) | DONE |
| WS-41.8 | `WS-41.8-mcs51-assembler.md` | Intel 8051 mini assembler (`engine/mcs51_asm.blood`) | DONE |
| WS-41.9 | `WS-41.9-avr-assembler.md` | AVR mini assembler (`engine/avr_asm.blood`) | DONE |
| WS-41.10 | `WS-41.10-m68k-assembler.md` | Motorola 68000 mini assembler (`engine/m68k_asm.blood`) | DONE |
| WS-41.11 | `WS-41.11-switch-multiarch.md` | Multi-arch switch table recovery (`engine/switch_multi.blood`) | DONE |
| WS-41.12 | `WS-41.12-rom-loader-integration.md` | ROM/cartridge detection in `Image.from_bytes` + `BinFormat.Rom` | DONE |

### Wave 42 — Integration VI, Phase 2 breadth batch F (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-42.1 | `WS-42.1-engine-integration-vii.md` | Dispatch for CHIP-8/i4004/eBPF/Alpha/RX/Propeller/M*CORE | DONE |
| WS-42.2 | `WS-42.2-chip8-i4004-lift.md` | CHIP-8 + Intel 4004 ESIL lifters | DONE |
| WS-42.3 | `WS-42.3-ebpf-alpha-lift.md` | eBPF + DEC Alpha ESIL lifters | DONE |
| WS-42.4 | `WS-42.4-rx-lift.md` | Renesas RX ESIL lifter | DONE |
| WS-42.5 | `WS-42.5-propeller-mcore-lift.md` | Propeller + M*CORE ESIL lifters (+ lint cleanup) | DONE |
| WS-42.6 | `WS-42.6-arc-decoder.md` | Synopsys ARC disassembler | DONE |
| WS-42.7 | `WS-42.7-c166-decoder.md` | Infineon C166/XC16x disassembler | DONE |
| WS-42.8 | `WS-42.8-cr16-decoder.md` | National CR16 disassembler | DONE |
| WS-42.9 | `WS-42.9-ebc-decoder.md` | EFI Byte Code disassembler | DONE |
| WS-42.10 | `WS-42.10-hexagon-decoder.md` | Qualcomm Hexagon disassembler | DONE |
| WS-42.11 | `WS-42.11-tms320-decoder.md` | TI TMS320C54x disassembler | DONE |
| WS-42.12 | `WS-42.12-tricore-decoder.md` | Infineon TriCore disassembler | DONE |
| WS-42.13 | `WS-42.13-vax-decoder.md` | DEC VAX disassembler | DONE |
| WS-42.14 | `WS-42.14-mcp-integration-vi.md` | MCP `assemble_8051`/`avr`/`m68k`, lift/open_raw new archs, multi-arch `switch_tables` (194 tools) | DONE |
| WS-42.15 | `WS-42.15-tui-integration-vi.md` | TUI `--raw` new archs + `:asm` console assembler | DONE |
| WS-42.16 | `WS-42.16-avr-ldd-std-fix.md` | Fix AVR `ldd`/`std` Y-pointer mask + regression tests | DONE |
| WS-42.17 | `WS-42.17-emulate-new-archs-ii.md` | 7 Wave 42 archs wired into `emulate_any` | DONE |

### Wave 43 — Integration VII, Phase 2 breadth batch G, Phase 3 start (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-43.1 | `WS-43.1-engine-integration-viii.md` | Dispatch for ARC/C166/CR16/EBC/Hexagon/TMS320/TriCore/VAX | DONE |
| WS-43.2 | `WS-43.2-arc-lift.md` | Synopsys ARC ESIL lifter | DONE |
| WS-43.3 | `WS-43.3-c166-cr16-lift.md` | Infineon C166 + National CR16 ESIL lifters | DONE |
| WS-43.4 | `WS-43.4-ebc-lift.md` | EFI Byte Code ESIL lifter (+ lint cleanup) | DONE |
| WS-43.5 | `WS-43.5-hexagon-lift.md` | Qualcomm Hexagon ESIL lifter | DONE |
| WS-43.6 | `WS-43.6-tms320-lift.md` | TI TMS320C54x ESIL lifter | DONE |
| WS-43.7 | `WS-43.7-tricore-lift.md` | Infineon TriCore ESIL lifter | DONE |
| WS-43.8 | `WS-43.8-vax-lift.md` | DEC VAX ESIL lifter | DONE |
| WS-43.9 | `WS-43.9-xcore-decoder.md` | XMOS XCore disassembler | DONE |
| WS-43.10 | `WS-43.10-m680x-decoder.md` | Motorola M680X (68HC11/CPU12) disassembler | DONE |
| WS-43.11 | `WS-43.11-core-debug-loader.md` | ELF core-dump debugger loader (`core_debug.blood`) | DONE |
| WS-43.12 | `WS-43.12-gdb-debug-session.md` | GDB remote debug session driver (`gdb_debug.blood`) | DONE |
| WS-43.13 | `WS-43.13-tui-debug-panes.md` | TUI Maps/Threads/Stack panes + Wave 43 `--raw` archs | DONE |
| WS-43.14 | `WS-43.14-mcp-integration-vii.md` | MCP lift/open_raw for Wave 43 archs (194 tools) | DONE |
| WS-43.15 | `WS-43.15-emulate-new-archs-iii.md` | 8 Wave 43 archs wired into `emulate_any` | DONE |

### Wave 44 — Integration VIII, Phase 2 depth batch (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-44.1 | `WS-44.1-engine-integration-ix.md` | Dispatch for XCore/M680X | DONE |
| WS-44.2 | `WS-44.2-xcore-lift.md` | XMOS XCore ESIL lifter | DONE |
| WS-44.3 | `WS-44.3-m680x-lift.md` | Motorola M680X ESIL lifter | DONE |
| WS-44.4 | `WS-44.4-m6809-assembler.md` | Motorola 6809 mini assembler | DONE |
| WS-44.5 | `WS-44.5-m65816-assembler.md` | WDC 65816 mini assembler | DONE |
| WS-44.6 | `WS-44.6-m6800-assembler.md` | Motorola 6800 mini assembler | DONE |
| WS-44.7 | `WS-44.7-tui-preferences-pane.md` | TUI Preferences pane + config prefs helpers | DONE |
| WS-44.8 | `WS-44.8-plugin-host.md` | Native capability-scoped plugin host (`plugin_host.blood`) | DONE |
| WS-44.9 | `WS-44.9-wasm-decompile-quality.md` | WASM decompiler expression/call quality pass | DONE |
| WS-44.10 | `WS-44.10-mcp-integration-viii.md` | MCP assembler tools, xcore/m680x lift/open_raw, core debug tools (199 tools) | DONE |
| WS-44.11 | `WS-44.11-tui-integration-vii.md` | TUI raw xcore/m680x + `:asm` 6809/65816/6800 | DONE |
| WS-44.12 | `WS-44.12-emulate-xcore-m680x.md` | XCore/M680X in `emulate_any` | DONE |

### Wave 45 — Phase 2 depth: embedded decompilers/assemblers, formats, dialogs (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-45.1 | `WS-45.1-decompile-m6502.md` | Structured decompiler for 6502/6800/65816 (`decompile_m6502.blood`) | DONE |
| WS-45.2 | `WS-45.2-decompile-6809.md` | Structured 6809 decompiler (`decompile_m6809.blood`) | DONE |
| WS-45.3 | `WS-45.3-decompile-z80.md` | Structured Z80 decompiler (`decompile_z80.blood`) | DONE |
| WS-45.4 | `WS-45.4-decompile-gb.md` | Structured Game Boy decompiler (`decompile_gb.blood`) | DONE |
| WS-45.5 | `WS-45.5-dex-annotations.md` | DEX annotation set/item parser (`dex_annotations.blood`) | DONE |
| WS-45.6 | `WS-45.6-dotnet-method-body.md` | .NET method body/exception parser (`dotnet_body.blood`) | DONE |
| WS-45.7 | `WS-45.7-gb-assembler.md` | Game Boy LR35902 mini assembler (`gb_asm.blood`) | DONE |
| WS-45.8 | `WS-45.8-spc700-assembler.md` | SPC700 mini assembler (`spc700_asm.blood`) | DONE |
| WS-45.9 | `WS-45.9-tui-dialogs.md` | TUI Help/Welcome/About overlays | DONE |
| WS-45.10 | `WS-45.10-mcp-plugin-host.md` | MCP plugin_host tools (202 tools) | DONE |
| WS-45.11 | `WS-45.11-multi-binary-project.md` | Multi-binary project model/persistence (`project_multi.blood`) | DONE |
| WS-45.12 | `WS-45.12-mcp-integration-ix.md` | MCP decompile new archs, assemble_gb/spc700, dex_annotations, dotnet_method_bodies (206 tools) | DONE |
| WS-45.13 | `WS-45.13-tui-integration-viii.md` | TUI Pseudo panes for new decompilers + `:asm` GB/SPC700 | DONE |

### Wave 46 — Phase 2 depth: more embedded decompilers, PDB/WASM detail, project UI (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-46.1 | `WS-46.1-decompile-sh.md` | Structured SuperH decompiler (`decompile_sh.blood`) | DONE |
| WS-46.2 | `WS-46.2-decompile-mcs51.md` | Structured 8051 decompiler (`decompile_mcs51.blood`) | DONE |
| WS-46.3 | `WS-46.3-decompile-avr.md` | Structured AVR decompiler (`decompile_avr.blood`) | DONE |
| WS-46.4 | `WS-46.4-decompile-spc700.md` | Structured SPC700 decompiler (`decompile_spc700.blood`) | DONE |
| WS-46.5 | `WS-46.5-decompile-i8080.md` | Structured i8080 decompiler (`decompile_i8080.blood`) | DONE |
| WS-46.6 | `WS-46.6-pdb-detail.md` | PDB DBI/module/section-contribution parser (`pdb_detail.blood`) | DONE |
| WS-46.7 | `WS-46.7-wasm-detail.md` | Unified WASM module detail/validation/name resolution (`wasm_detail.blood`) | DONE |
| WS-46.8 | `WS-46.8-tui-integration-ix.md` | TUI Pseudo panes for new archs + `:project` multi-binary commands | DONE |
| WS-46.9 | `WS-46.9-mcp-integration-x.md` | MCP decompile dispatch, save/load multi-project, plugin host lifecycle (211 tools) | DONE |

### Wave 47 — Phase 2 depth: embedded decompilers, .NET/PDB detail, plugin host TUI (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-47.1 | `WS-47.1-decompile-xcore.md` | Structured XCore decompiler (`decompile_xcore.blood`) | DONE |
| WS-47.2 | `WS-47.2-decompile-arc.md` | Structured ARC decompiler (`decompile_arc.blood`) | DONE |
| WS-47.3 | `WS-47.3-decompile-msp430.md` | Structured MSP430 decompiler (`decompile_msp430.blood`) | DONE |
| WS-47.4 | `WS-47.4-decompile-v850.md` | Structured V850 decompiler (`decompile_v850.blood`) | DONE |
| WS-47.5 | `WS-47.5-decompile-h8300.md` | Structured H8/300H decompiler (`decompile_h8300.blood`) | DONE |
| WS-47.6 | `WS-47.6-dotnet-tables.md` | Full .NET metadata table parser (`dotnet_tables.blood`) | DONE |
| WS-47.7 | `WS-47.7-pdb-lookup.md` | PDB address lookup/aggregate summary (`pdb_lookup.blood`) | DONE |
| WS-47.8 | `WS-47.8-tui-integration-x.md` | TUI Pseudo panes + plugin host console commands | DONE |
| WS-47.9 | `WS-47.9-mcp-integration-xi.md` | MCP decompile new archs, pdb_lookup, wasm_detail, dotnet_tables (215 tools) | DONE |

### Wave 48 — Phase 2 depth: remaining decompilers + Mach-O ObjC detail (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-48.1 | `WS-48.1-decompile-xap.md` | Structured XAP decompiler (`decompile_xap.blood`) | DONE |
| WS-48.2 | `WS-48.2-decompile-i4004.md` | Structured i4004 decompiler (`decompile_i4004.blood`) | DONE |
| WS-48.3 | `WS-48.3-decompile-m680x.md` | Structured M680X decompiler (`decompile_m680x.blood`) | DONE |
| WS-48.4 | `WS-48.4-decompile-xtensa.md` | Structured Xtensa decompiler (`decompile_xtensa.blood`) | DONE |
| WS-48.5 | `WS-48.5-decompile-s390.md` | Structured S390 decompiler (`decompile_s390.blood`) | DONE |
| WS-48.6 | `WS-48.6-decompile-mcore.md` | Structured M*CORE decompiler (`decompile_mcore.blood`) | DONE |
| WS-48.7 | `WS-48.7-macho-objc-extra.md` | Mach-O ObjC categories/protocols/properties/ivars parser (`macho_objc_extra.blood`) | DONE |
| WS-48.8 | `WS-48.8-tui-integration-xi.md` | TUI Pseudo panes for Wave 48 archs | DONE |
| WS-48.9 | `WS-48.9-mcp-integration-xii.md` | MCP decompile dispatch + macho_objc_meta (216 tools) | DONE |

### Wave 49 — Phase 2 depth: 10 more embedded decompilers (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-49.1 | `WS-49.1-decompile-v810.md` | Structured V810 decompiler | DONE |
| WS-49.2 | `WS-49.2-decompile-rl78.md` | Structured RL78 decompiler | DONE |
| WS-49.3 | `WS-49.3-decompile-h8500.md` | Structured H8/500 decompiler | DONE |
| WS-49.4 | `WS-49.4-decompile-mcs96.md` | Structured MCS-96 decompiler | DONE |
| WS-49.5 | `WS-49.5-decompile-or1k.md` | Structured OpenRISC 1000 decompiler | DONE |
| WS-49.6 | `WS-49.6-decompile-loongarch.md` | Structured LoongArch decompiler | DONE |
| WS-49.7 | `WS-49.7-decompile-chip8.md` | Structured CHIP-8/SCHIP decompiler | DONE |
| WS-49.8 | `WS-49.8-decompile-ebpf.md` | Structured eBPF decompiler | DONE |
| WS-49.9 | `WS-49.9-decompile-alpha.md` | Structured DEC Alpha decompiler | DONE |
| WS-49.10 | `WS-49.10-decompile-rx.md` | Structured Renesas RX decompiler | DONE |
| WS-49.11 | `WS-49.11-tui-integration-xii.md` | TUI Pseudo panes for Wave 49 archs | DONE |
| WS-49.12 | `WS-49.12-mcp-integration-xiii.md` | MCP decompile dispatch for Wave 49 archs (216 tools) | DONE |

### Wave 50 — Phase 2 depth: final decompiler batch (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-50.1 | `WS-50.1-decompile-propeller.md` | Structured Propeller decompiler | DONE |
| WS-50.2 | `WS-50.2-decompile-c166.md` | Structured C166/XC16x decompiler | DONE |
| WS-50.3 | `WS-50.3-decompile-cr16.md` | Structured CR16 decompiler | DONE |
| WS-50.4 | `WS-50.4-decompile-ebc.md` | Structured EBC decompiler | DONE |
| WS-50.5 | `WS-50.5-decompile-hexagon.md` | Structured Hexagon decompiler | DONE |
| WS-50.6 | `WS-50.6-decompile-tms320.md` | Structured TMS320C54x decompiler | DONE |
| WS-50.7 | `WS-50.7-decompile-tricore.md` | Structured TriCore decompiler | DONE |
| WS-50.8 | `WS-50.8-decompile-vax.md` | Structured VAX decompiler | DONE |
| WS-50.9 | `WS-50.9-decompile-x86.md` | Structured x86 32-bit decompiler | DONE |
| WS-50.10 | `WS-50.10-decompile-dalvik.md` | Structured Dalvik decompiler | DONE |
| WS-50.11 | `WS-50.11-tui-integration-xiii.md` | TUI Pseudo panes for Wave 50 archs | DONE |
| WS-50.12 | `WS-50.12-mcp-integration-xiv.md` | MCP decompile dispatch for Wave 50 archs | DONE |

### Wave 51 — Phase 2 final polish: corpus/fuzz, data xrefs, hardening, TUI diagnostics (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-51.1 | `WS-51.1-data-xrefs-multi-extension.md` | Multi-arch data xref extension to Wave 40-50 archs | DONE |
| WS-51.2 | `WS-51.2-corpus-fuzz-expansion.md` | Corpus 170 fixtures/180 checks; parser fuzz 31 fixtures/744 mutations | DONE |
| WS-51.3 | `WS-51.3-tui-diagnostics-commands.md` | TUI `:dex`/`:dotnet`/`:wasm`/`:pdblookup` diagnostics commands | DONE |
| WS-51.4 | `WS-51.4-parser-hardening-tests.md` | Malformed-input hardening sweeps across Wave 40-50 parsers | DONE |

### Phase 6 — Optional post-release expansion (parked Phase 2 long tail)

Phase 2 wave work is complete through Wave 51. The remaining long-tail depth (full ISA/decoder/
assembler coverage, complete PDB/.NET/DEX/WASM and BIOS/raw/archive format loaders, analysis/
decompiler fidelity, TUI/plugin/tooling polish, extra corpus/benchmarks) is parked in
`docs/PORT_PLAN.md` Phase 6 for post-release expansion rather than blocking the next release
train. Next active work is Phase 3 debugger parity.

### Wave 52 — Phase 3 debugger: AArch64 backend model, GDB RSP server, watchpoints, core dump TUI/backtrace (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-52.1 | `WS-52.1-aarch64-linux-debug-backend.md` | AArch64 NT_PRSTATUS/regset/DBGWCR pure backend model (`blure.debug/aarch64_linux.blood`) | DONE |
| WS-52.2 | `WS-52.2-gdb-rsp-server.md` | Sans-I/O GDB RSP server state machine (`engine/gdb_server.blood`) | DONE |
| WS-52.3 | `WS-52.3-watchpoints-debugregs.md` | Watchpoint model + x86-64 DR0-DR7 encoding helpers (`blure.debug/watchpoint.blood`) | DONE |
| WS-52.4 | `WS-52.4-tui-core-debug.md` | TUI `--core` post-mortem integration in Debug/Maps/Threads/Stack panes | DONE |
| WS-52.5 | `WS-52.5-core-backtrace.md` | Core-dump DWARF CFI backtrace walker (`engine/core_backtrace.blood`) | DONE |

### Wave 53 — Phase 3 debugger: live watchpoints, GDB net bridge, core backtrace TUI/MCP (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-53.1 | `WS-53.1-ptrace-watchpoints.md` | Live x86-64 ptrace hardware watchpoints (`blure.debug/ptrace_watch.blood`) | DONE |
| WS-53.2 | `WS-53.2-mcp-debug-tools.md` | MCP `core_backtrace` tool (217 tools) | DONE |
| WS-53.3 | `WS-53.3-tui-core-backtrace.md` | TUI core CFI backtrace + selected-thread registers in Debug/Stack panes | DONE |
| WS-53.4 | `WS-53.4-gdb-net-bridge.md` | GDB RSP bounded network bridge (`blure.mcp/gdb_net.blood`, `--gdb-listen`) + script | DONE |
| WS-53.5 | `WS-53.5-debug-session-watchpoints.md` | Pure `DebugSession` watchpoint model/hit checks | DONE |
| WS-53.6 | `WS-53.6-gdb-server-backend.md` | GDB RSP backend adapter over core dumps/debug sessions (`engine/gdb_backend.blood`) | DONE |

### Wave 54 — Phase 3 debugger: watchpoint TUI/MCP/RPC, AArch64 bindings, macOS/Windows models (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-54.1 | `WS-54.1-aarch64-ptrace-bindings.md` | AArch64 Linux ptrace host bindings (`blure.debug/aarch64_ptrace.blood`) | DONE |
| WS-54.2 | `WS-54.2-mcp-watchpoint-tools.md` | MCP live + session watchpoint tools (223 tools) | DONE |
| WS-54.3 | `WS-54.3-tui-watchpoints.md` | TUI `:dbg watch` commands + Debug pane watchpoint display | DONE |
| WS-54.4 | `WS-54.4-macos-debug-model.md` | Pure macOS/Darwin debug model & codecs (`blure.debug/macos_debug.blood`) | DONE |
| WS-54.5 | `WS-54.5-windows-debug-model.md` | Pure Windows x64 debug model & codecs (`blure.debug/windows_debug.blood`) | DONE |
| WS-54.6 | `WS-54.6-daemon-watchpoint-rpc.md` | Daemon `/rpc/debug/{set,clear,list}_watchpoint` endpoints | DONE |

### Wave 55 — Phase 3 polish: remote watchpoints, live GDB backend, backend facade, core arches, hit events (DONE)

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-55.1 | `WS-55.1-tui-remote-watchpoints.md` | TUI remote watchpoint RPC wiring + Debug pane display + remote PTY checks | DONE |
| WS-55.2 | `WS-55.2-gdb-live-backend.md` | Live ptrace backend for GDB RSP bridge (`gdb_live_backend.blood`) + script checks | DONE |
| WS-55.3 | `WS-55.3-debug-backend-facade.md` | Cross-platform debug backend facade/capabilities/requests (`blure.debug/backend.blood`) | DONE |
| WS-55.4 | `WS-55.4-core-debug-more-arches.md` | Core-debug/backtrace mappings for ARM/Thumb, RISC-V, MIPS, PowerPC | DONE |
| WS-55.5 | `WS-55.5-debug-watchpoint-hit-events.md` | DebugSession watchpoint hit events/stop reporting | DONE |

### Wave 3 — Debugger parity (planned)

- WS-3.1 Linux x86-64 ptrace backend (attach/launch, breakpoints, step, continue, regs, memory,
  maps, threads, backtrace).
- WS-3.2 AArch64 debugger; GDB remote protocol.
- WS-3.3 TUI debug panes (registers, stack, breakpoints, threads, backtrace, maps).
- WS-3.4 MCP debug tools + debugger session model.

### Wave 4 — Full UX parity and decompiler (planned)

- WS-4.1 Graph/CFG/call-graph rendering in TUI (`pkg/graph` + canvas).
- WS-4.2 Native decompiler (design after IL exists; large dedicated effort).
- WS-4.3 Heap analysis (glibc), basefind, FLIRT UI, types interaction, write commands.
- WS-4.4 Themes, layouts, preferences, shortcuts, welcome/help, plugin API (Blood/Lua).
- WS-4.5 Remainder of Cutter widget/dialog parity checklist.

### Wave 5 — Hardening and release (planned)

- Fuzzing/property tests, benchmarks, packaging/releases, docs site, migration guide.

## Brief template

```markdown
# WS-X.Y — Title

## Goal
One paragraph describing the observable outcome.

## Background / references
Upstream files to study (Cutter/rizin paths), docs, existing Blood packages.

## File scope
Exact files/packages you own; what you must NOT edit.

## Interfaces
Types/functions/contracts you expose or consume. Frozen shared interfaces.

## Work items
Numbered concrete steps, including edge cases and malformed input.

## Acceptance tests
Concrete `blood test` cases and MCP/TUI behavior to verify.

## Commands
blood check / blood test / blood build commands.

## Out of scope
Explicitly deferred pieces.
```

## Integration protocol

At the end of a wave the integrator:

1. Runs `blood pkg lock`, `blood check`, `blood test`, `blood lint`, builds both binaries, and
   runs the MCP stdio smoke test (`initialize` → `tools/list` → `tools/call open` →
   `tools/call hexdump`).
2. Reviews changes to frozen interfaces and updates `docs/ARCHITECTURE.md`.
3. Updates this status board and creates the next wave's briefs.
4. If a Blood bug was hit, confirms it is recorded in `docs/BLOOD_NOTES.md` with a minimal repro
   and workaround.

### Phase 4 — Full UX parity (Waves 56-61)

Phase 4 closes the Cutter UX/plugin parity list in `docs/UPSTREAM.md` and
`docs/PHASE4_PARITY.md`. Waves 56-61 are tracked below as they are claimed and integrated.

#### Wave 56 — Phase 4 UX foundations: write/session/heap/register/task models, TUI inspection panes

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-56.1 | `WS-56.1-write-ops.md` | Engine bounded write operations (`write_ops.blood`) | DONE |
| WS-56.2 | `WS-56.2-session-db.md` | Engine bounded session database (`session_db.blood`) | DONE |
| WS-56.3 | `WS-56.3-heap-arena.md` | Engine glibc heap arena/bins model (`heap_arena.blood`) | DONE |
| WS-56.4 | `WS-56.4-reg-profile-task-model.md` | Engine register profiles + bounded task model | DONE |
| WS-56.5 | `WS-56.5-tui-inspection-panes.md` | TUI Symbols/Classes/Globals/Headers/Overview panes + list filter | DONE |

#### Wave 57 — Phase 4 analysis tools: function vars/rename, MCP tool pack, TUI Heap/Flirt/Basefind/SDB

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-57.1 | `WS-57.1-function-vars.md` | Engine function variables + name override model (`function_vars.blood`) | DONE |
| WS-57.2 | `WS-57.2-mcp-phase4-tools.md` | MCP write/session DB/heap/register-profile/task tools (238 tools) | DONE |
| WS-57.3 | `WS-57.3-tui-analysis-panes.md` | TUI Heap/Flirt/Basefind/SDB panes + write/hexdump range commands | DONE |

#### Wave 58 — Phase 4 dialogs/processes: procfs helpers, MCP function vars, TUI edit/dialog parity

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-58.1 | `WS-58.1-proc-list.md` | Engine procfs process-list parsers + bounded host listing (`proc_list.blood`) | DONE |
| WS-58.2 | `WS-58.2-mcp-function-vars.md` | MCP rename/function-var tools (244 tools) | DONE |
| WS-58.3 | `WS-58.3-tui-dialogs-processes.md` | TUI Processes/Regprofile panes, annotation modes, rename/var/editstr/editinsn/interval/global/newfile/version commands | DONE |

#### Wave 59 — Phase 4 preferences/themes/keymaps/layouts

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-59.1 | `WS-59.1-config-prefs.md` | Extended optional `engine.Config` preference fields/helpers/validation | DONE |
| WS-59.2 | `WS-59.2-custom-theme-keymap.md` | Engine custom theme color editing + keymap bind/unbind/JSON helpers | DONE |
| WS-59.3 | `WS-59.3-layout-manager.md` | Engine layout presets wide/tall/compact/focus (`layout.blood`) | DONE |
| WS-59.4 | `WS-59.4-tui-prefs-themes-layouts.md` | TUI categorized prefs, custom theme/keymap editors, layout application, `Dialog.Init` editor, persistence | DONE |

#### Wave 60 — Phase 4 plugin runtime/project/init models

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-60.1 | `WS-60.1-plugin-runtime.md` | Engine plugin runtime: hook dispatch, state CRUD, log, expanded pure commands (`plugin_runtime.blood`) | DONE |
| WS-60.2 | `WS-60.2-project-multi-ux.md` | Multi-project UX editing/lookup helpers (labels/seek/comments/notes/arch/base/active) | DONE |
| WS-60.3 | `WS-60.3-init-file.md` | Bounded init-file parse/join/validate model (`init_file.blood`) | DONE |

#### Wave 61 — Phase 4 finish: TUI plugin/project/tasks, MCP runtime tools, PTY coverage, sign-off

| ID | Brief | Scope / result | Status |
|---|---|---|---|
| WS-61.1 | `WS-61.1-tui-plugin-project-tasks.md` | TUI `:plugin runtime ...`, Projects pane + project editing/mapfile/subbin, Tasks pane + `:task` commands | DONE |
| WS-61.2 | `WS-61.2-mcp-plugin-runtime.md` | MCP plugin runtime tools (7 new => 251 tools) | DONE |
| WS-61.3 | `WS-61.3-phase4-pty-coverage.md` | Headless Phase 4 PTY parity script (`scripts/verify_phase4_pty.py`) + CI wiring | DONE |
| WS-61.4 | `PHASE4_PARITY.md` | Phase 4 parity sign-off checklist and docs updates | DONE |

Phase 4 is complete (Waves 56-61). Remaining work is Phase 5 hardening/release (next release
target 0.6.0); optional Phase 2 long-tail depth stays parked in Phase 6 per `docs/PORT_PLAN.md`.
