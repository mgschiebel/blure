# Phase 4 — Full UX parity checklist

Phase 4 closes the Cutter UX/plugin parity list in `docs/UPSTREAM.md`. It was delivered in
Waves 56-61 (status board in `docs/WORKSTREAMS.md`). Every item below maps an upstream Cutter
widget/dialog/preference/core service to its TUI pane, overlay, native command, or documented
replacement, plus the engine/MCP surface and tests that cover it.

Status: all rows **DONE**. "Folded" means the Cutter feature is an explicit mode/dialog inside
an existing pane rather than a separate top-level pane. Tests live in the sibling `*_tests.blood`
files named by the Wave 56-61 briefs (`docs/workstreams/WS-56.*` through `WS-61.*`).

## Widgets (`../cutter/src/widgets`)

| Cutter widget | blure equivalent | Wave | Status |
|---|---|---|---|
| Dashboard / Overview | `Overview` pane (`:overview`/`:dashboard`/`:home`) with format/arch/entry/counts/annotations/config summary | 56 | DONE |
| Disassembly | `Disassembly` pane; bytes hex hidden when `show_bytes` pref is false | existing/59 | DONE |
| DisassemblerGraphView | `Graph` pane (`call`/`cfg`) + `exportdot`/`exportcfg`; node clamp via `graph_max_nodes` | existing/59 | DONE |
| Hexdump / HexWidget | `Hexdump` pane + `:hexdump <addr> [len]` (local range 1..=4096) | 57 | DONE |
| Decompiler | `Pseudo` pane (all dispatched arches, structured + flat fallback) | existing | DONE |
| Functions | `Functions` pane + generic `:filter` + session rename overrides | existing/56/58 | DONE |
| Imports | `Imports` pane + `:filter` + `show_imports` pref | existing/56/59 | DONE |
| Exports | `Exports` pane + `:filter` | existing/56 | DONE |
| Symbols | `Symbols` pane + `:filter` + `symbols_demangle` pref | 56/59 | DONE |
| Strings | `Strings` pane + `:search`/`:filter` | existing/56 | DONE |
| Sections | `Sections` pane + `:filter` | existing/56 | DONE |
| Segments | `Segments` pane | existing | DONE |
| Classes | `Classes` pane (ELF RTTI/vtables/classes; local extraction) | 56 | DONE |
| Types | `Types` pane, `:type`, `:apply`/`:unapply`, function var types (`:var type`) | existing/58 | DONE |
| Headers | `Headers` pane (format/header/counts summary) | 56 | DONE |
| Search | Generic `:filter` + `:search` + `:search bytes` + Basefind/Flirt panes | 56/57 | DONE |
| Console | `:` command console (help text lists full grammar) | existing | DONE |
| Registers | Folded into `Debug` pane + `:dbg regs`/`:dbg setreg` | existing | DONE |
| Stack | `Stack` pane (live/core backtrace) | existing | DONE |
| Breakpoints | Folded into `Debug` pane + `:dbg bp`/`:dbg bpc` | existing | DONE |
| Threads | `Threads` pane | existing | DONE |
| Processes | `Processes` pane (`:proc`/`:processes`/`:attach <pid>`) | 58 | DONE |
| Backtrace | `Stack` pane (`:stack`/`:dbg bt`) | existing | DONE |
| MemoryMap | `Maps` pane | existing | DONE |
| GlibcHeap / heap dock / bins graph | `Heap` pane (`:heap [addr [len]]`) + engine `heap`/`heap_arena` + MCP `heap_chunks`/`heap_arena` | 56/57 | DONE |
| VTables | `Vtables` pane (`:vtables`/`:cls`) | existing | DONE |
| Relocs | `Relocs` pane | existing | DONE |
| Resources | `Resources` pane | existing | DONE |
| SDB | `SDB` pane + `:sdb set/get/list/remove/clear/sync` + MCP `session_db_*` | 56/57 | DONE |
| Flirt | `Flirt` pane (`:flirt <path>` for `.pat`/`.sig`) + MCP `search_flirt`/`search_flirt_sig` | 57 | DONE |
| Entrypoint | `Overview` entrypoint row + `:entry` | existing/56 | DONE |
| Globals | `Globals` pane + `:filter` + `:global <addr> [size] <name>` flags | 56/58 | DONE |
| Flags | Folded into `Annotations` pane (`:flags` / `:annotations flags`) | 58 | DONE |
| Comments | Folded into `Annotations` pane (`:comments` / `:annotations comments`) | 58 | DONE |
| Bookmarks/Marks | Folded into `Annotations` pane (`:bookmarks` mode) + `:bookmark`/`:mark` | 58 | DONE |
| Overview | `Overview` pane | 56 | DONE |
| Graph / CallGraph | `Graph` pane (`:graph call|cfg`) | existing | DONE |
| RizinGraphWidget | Graph pane rendering + DOT export (`exportdot`/`exportcfg`) | existing | DONE |
| ListDockWidget / AbstractFilterView | Generic `:filter <text>` on list panes; Esc/empty/pane switch clears | 56 | DONE |
| AddressRangeScrollBar | Pane cursor/window scrolling + mouse wheel/click | existing | DONE |
| Tasks | `Tasks` pane (`:tasks`/`:task create|start|update|finish|cancel|list|clear`) + engine `task_model` + MCP `task_*` | 56/57/61 | DONE |

## Dialogs (`../cutter/src/dialogs`)

| Cutter dialog | blure equivalent | Wave | Status |
|---|---|---|---|
| InitialOptions / NewFile | Welcome overlay + `:open <path>` / `:newfile <path>` | existing/58 | DONE |
| Xrefs | `Xrefs` pane (code/data modes) | existing | DONE |
| Comments | `:comment`/`:uncomment` + Annotations comments mode | existing/58 | DONE |
| Flag | `:flag`/`:unflag` + Annotations flags mode | existing/58 | DONE |
| EditString | `:editstr <addr> <text>` (in-memory patch via `engine.patch_bytes`) | 58 | DONE |
| EditInstruction | `:editinsn <addr> <asm>` (arch mini-assembler + in-memory patch) | 58 | DONE |
| EditFunction | `:rename`/`:unrename <addr|name> <newname>` over `engine.NameOverrides` + MCP `rename_function`/`list_renames` | 57/58 | DONE |
| EditMethod | `:method <index|name>` JVM method selector | existing | DONE |
| EditVariables | `:var list/add/remove/rename/type/comment` over `engine.FunctionVars` + MCP `function_var_*` | 57/58 | DONE |
| EditRegProfile / RegisterProfile / ProfileDirectives | `Regprofile` pane + `:regprofile [arch|parse <directives>]` + engine `reg_profile`/MCP `register_profile` | 56/57/58 | DONE |
| GlobalVariable | `:global <addr> [size] <name>` (flag-backed global) | 58 | DONE |
| Breakpoints | Folded into `Debug` pane + `:dbg bp`/`:dbg bpc` | existing | DONE |
| RemoteDebug / NativeDebug | `--connect` remote mode + `:dbg launch/attach/...` | existing | DONE |
| AttachProc | `Processes` pane + `:proc`/`:attach <pid>` + `engine.proc_list` | 58 | DONE |
| MapFile / SubBinarySelector | Multi-binary project `:project add/use` + project-backed `:mapfile`/`:subbin` aliases (metadata only, no fake IO maps) | existing/60/61 | DONE |
| TypesInteraction / TypesVariables | Types pane (`:type`, `:apply`) + `:var type` | existing/58 | DONE |
| HexdumpRange | `:hexdump <addr> [len]` (local; clamped 1..=4096) | 57 | DONE |
| Mark / Interval | `:bookmark`/`:mark`, `:interval <addr> <size> <name>` flags, Annotations modes | existing/58 | DONE |
| StringList | `Strings` pane filter + `:filter` | existing/56 | DONE |
| WriteCommands (base64/duplicate/inc/dec) | `:write base64|dup|inc|dec` + engine `write_ops` + MCP `write_*` (in-memory only) | 56/57 | DONE |
| GlibcHeapInfo / GlibcHeapBins / ArenaInfo | `Heap` pane sections + engine `heap`/`heap_arena` + MCP `heap_chunks`/`heap_arena` | 56/57 | DONE |
| basefind tool | `Basefind` pane (`:basefind [ptr_size] [limit]`) + MCP `basefind` | 57 | DONE |
| LayoutManager | Engine `layout` presets (`wide`/`tall`/`compact`/`focus`) + `:layout [name|list|next]` + `sidebar_width`/`compact_ui` prefs | 59 | DONE |
| About / VersionInfo / Welcome | About/Welcome overlays (`:about`, `:welcome`, `:version`) | existing/58 | DONE |
| RizinPlugins | `Plugins` pane + plugin host + `:plugin runtime ...` (hooks/commands/state/log) + MCP `plugin_*`/`plugin_runtime_*` | existing/60/61 | DONE |
| RizinTask / AsyncTask | `Tasks` pane + engine `task_model` + MCP `task_*` | 56/57/61 | DONE |
| MultitypeFileSave | Multi-binary project save/load + editor helpers (`:project ...`, `:projects`) | existing/60/61 | DONE |

## Preferences (`../cutter/src/dialogs/preferences`)

| Cutter preference page | blure equivalent | Wave | Status |
|---|---|---|---|
| Preferences | `Prefs` pane (categorized rows + Enter cycling; `:config set <key> <value>`) | 59 | DONE |
| AsmOptions | Config `asm_syntax` + `show_bytes`; Disassembly hides byte hex when disabled (syntax stored/validated; Intel rendering) | 59 | DONE |
| AppearanceOptions | Config `compact_ui`/`show_bytes` + custom theme colors | 59 | DONE |
| GraphOptions | Config `graph_max_nodes` clamps Graph pane nodes | 59 | DONE |
| InitializationFileEditor | `Dialog.Init` overlay + `:init [path|reload|set|append|clear|save]` + `engine.init_file` (view/edit/save; not auto-executed at startup) | 59/60 | DONE |
| DebugOptions | Config `debug_verbose` pref (stored/validated, effective helper) | 59 | DONE |
| PluginsOptions | Config `plugins_auto_load`/`plugin_ui_commands` prefs + plugin runtime capability enforcement | 59/60 | DONE |
| AnalysisOptions | Config `analysis_max_functions` pref (stored/validated, effective helper) | 59 | DONE |
| ShortcutOptions | `:keymap bind/unbind/reset/list` custom bindings + persisted `custom_keymap_json` | 59 | DONE |
| SymbolsOptions | Config `symbols_demangle`/`show_imports` prefs applied to Symbols/Imports rendering | 59 | DONE |
| InterfaceOptions | Config `compact_ui`/`sidebar_width`/`layout` + layout presets applied to draw | 59 | DONE |
| RizinConfigOptions | Native config keys via `:config set <key> <value>`/`:config` summary/`:prefs` (no rizin compatibility) | 59 | DONE |
| ColorThemeEdit | `:theme edit <role> <#rrggbb>`, `:theme reset`, `:theme list` custom palette + persistence | 59 | DONE |
| LayoutManager | `:layout [name|list|next]` presets wide/tall/compact/focus + sidebar/header/tab compaction | 59 | DONE |

## Core services (`../cutter/src/core`, `common/`, `plugins/`, `shortcuts/`)

| Cutter service | blure equivalent | Wave | Status |
|---|---|---|---|
| MainWindow orchestration | TUI app shell/panes/layout manager/prefs/plugins | existing/59 | DONE |
| CutterApplication / Main | `blure-tui` + `blure-mcp` entry points | existing | DONE |
| Configuration / TempConfig | `engine.config` extended prefs + TUI `:config`/`:saveconfig`/`:loadconfig` | existing/59 | DONE |
| RizinWrapper / RizinCpp / CutterJson | Engine API + `std.json` DTOs | existing | DONE |
| Sessions / DebugController | `protocol` + `engine.debug`/`blure.debug` | existing | DONE |
| ColorThemeWorker / themes | `engine.theme` built-ins + custom theme editor (`theme_with_color`, JSON) | existing/59 | DONE |
| ShortcutManager / DefaultShortcuts | `engine.keymap` built-ins + custom binding editor (`keymap_bind`/`unbind`, JSON) | existing/59 | DONE |
| PluginManager | Native Blood plugin manifest/host + stateful plugin runtime + TUI/MCP tools | existing/60/61 | DONE |
| Python bindings | Replaced by MCP (251 structured tools) | existing | DONE |
| GUI-only (updater, crash reporter, HiDPI, QSvg) | Dropped (terminal UI) | n/a | DONE |

## Sign-off notes

- Phase 4 waves 56-61 are complete and integrated on `main`; full workspace gate passes:
  `blood check`, `blood lint` (0 findings), `blood test` (**4193 tests**), both binaries build,
  corpus (170 fixtures/180 checks), parser fuzz (31 fixtures/744 mutations), MCP malformed-arg
  fuzz (251 tools/1551 calls, server alive/state unchanged), `verify_tui_pty`,
  `verify_phase4_pty` (154 checks), `verify_remote_pty`, `verify_gdb_net`, secret scan
  (1388 files).
- Additive scope notes: Blood 0.0.25 has no Lua package, so plugins are native Blood manifests +
  capability-scoped runtime built-ins, not scripts; `:mapfile`/`:subbin` are project-backed
  metadata aliases; `:init` views/edits/saves init files but does not execute them at startup;
  write/edit operations patch the in-memory image only and never write binaries to disk.
- Remaining depth beyond Phase 4 is parked in `docs/PORT_PLAN.md` Phase 6; Phase 5
  hardening/release (0.6.0 target) is next.
