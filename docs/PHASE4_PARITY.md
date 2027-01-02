# Phase 4 — Full UX parity checklist

Phase 4 closes the Cutter UX/plugin parity list in `docs/UPSTREAM.md`. It is worked as Waves
56-61 (plan + status in `docs/WORKSTREAMS.md`). Each item below maps an upstream Cutter
widget/dialog/preference/core service to its TUI pane, overlay, native command, or documented
replacement, plus the engine/MCP surface it uses.

Status values: `TODO` → `DONE`. "Folded" means the Cutter feature is an explicit mode/dialog
inside an existing pane rather than a separate top-level pane.

## Widgets (`../cutter/src/widgets`)

| Cutter widget | blure equivalent | Wave | Status |
|---|---|---|---|
| Dashboard / Overview | `Overview` pane (binary/session summary) | 56 | TODO |
| Disassembly | `Disassembly` pane | existing | DONE |
| DisassemblerGraphView | `Graph` pane (`call`/`cfg`) + `exportdot`/`exportcfg` | existing | DONE |
| Hexdump / HexWidget | `Hexdump` pane + `:hexdump <addr> [len]` | 57 | TODO |
| Decompiler | `Pseudo` pane (all dispatched arches) | existing | DONE |
| Functions | `Functions` pane + filter | 56 | TODO |
| Imports | `Imports` pane + filter | existing/56 | TODO |
| Exports | `Exports` pane + filter | existing/56 | TODO |
| Symbols | `Symbols` pane + filter | 56 | TODO |
| Strings | `Strings` pane + filter/search | existing/56 | TODO |
| Sections | `Sections` pane + filter | existing/56 | TODO |
| Segments | `Segments` pane | existing | DONE |
| Classes | `Classes` pane (RTTI/vtables/classes) | 56 | TODO |
| Types | `Types` pane, `:type`, `:apply`/`:unapply` + function var types | 56/58 | TODO |
| Headers | `Headers` pane (format/header summary) | 56 | TODO |
| Search | Generic list filter + `:search` / `:search bytes` | 56 | TODO |
| Console | `:` command console | existing | DONE |
| Registers | Folded into `Debug` pane + `:dbg regs` | existing | DONE |
| Stack | `Stack` pane (live/core backtrace) | existing | DONE |
| Breakpoints | Folded into `Debug` pane + `:dbg bp`/`bpc` | existing | DONE |
| Threads | `Threads` pane | existing | DONE |
| Processes | `Processes` pane + `:proc`/`:processes` + attach | 58 | TODO |
| Backtrace | `Stack` pane (`:stack`/`:dbg bt`) | existing | DONE |
| MemoryMap | `Maps` pane | existing | DONE |
| GlibcHeap / heap dock / bins graph | `Heap` pane (chunks/arena/bins) + MCP heap tools | 56/57 | TODO |
| VTables | `Vtables` pane | existing | DONE |
| Relocs | `Relocs` pane | existing | DONE |
| Resources | `Resources` pane | existing | DONE |
| SDB | `SDB` pane + `:sdb set/get/list/remove` + MCP session db tools | 56/57 | TODO |
| Flirt | `Flirt` pane + `:flirt <path>` + MCP FLIRT tools | 57 | TODO |
| Entrypoint | `Overview` entrypoint row + `:entry` | existing/56 | TODO |
| Globals | `Globals` pane + filter | 56 | TODO |
| Flags | Folded into `Annotations` pane (`:flags` mode) | 58 | TODO |
| Comments | Folded into `Annotations` pane (`:comments` mode) | 58 | TODO |
| Bookmarks/Marks | Folded into `Annotations` pane (`:bookmarks` mode) | 58 | TODO |
| Overview | `Overview` pane | 56 | TODO |
| Graph / CallGraph | `Graph` pane (`:graph call|cfg`) | existing | DONE |
| RizinGraphWidget | Graph pane rendering + DOT export | existing | DONE |
| ListDockWidget / AbstractFilterView | Generic `:filter <text>` on list panes | 56 | TODO |
| AddressRangeScrollBar | Folded into pane cursor/window scrolling + wheel/click | existing | DONE |
| Tasks | `Tasks` pane (bounded task model) | 60/61 | TODO |

## Dialogs (`../cutter/src/dialogs`)

| Cutter dialog | blure equivalent | Wave | Status |
|---|---|---|---|
| InitialOptions / NewFile | Welcome overlay + `:open <path>` / `:newfile <path>` | 58 | TODO |
| Xrefs | `Xrefs` pane (code/data modes) | existing | DONE |
| Comments | `:comment`/`:uncomment` + Annotations comments mode | existing/58 | TODO |
| Flag | `:flag`/`:unflag` + Annotations flags mode | existing/58 | TODO |
| EditString | `:editstr <addr> <text>` (in-memory patch) | 58 | TODO |
| EditInstruction | `:editinsn <addr> <asm>` (assemble + in-memory patch) | 58 | TODO |
| EditFunction | `:rename <addr|name> <newname>` session rename map | 57/58 | TODO |
| EditMethod | `:method <index|name>` JVM method selector | existing | DONE |
| EditVariables | `:var add|remove|rename|type|comment` function var model | 57/58 | TODO |
| EditRegProfile / RegisterProfile / ProfileDirectives | `Regprofile` pane + `:regprofile` / profile directive parser | 56/58 | TODO |
| GlobalVariable | `:global <addr> <name>` (flag-backed global) | 58 | TODO |
| Breakpoints | Folded into `Debug` pane + `:dbg bp`/`bpc` | existing | DONE |
| RemoteDebug / NativeDebug | `--connect` remote mode + `:dbg launch/attach/...` | existing | DONE |
| AttachProc | `Processes` pane + `:proc`/`:attach <pid>` | 58 | TODO |
| MapFile / SubBinarySelector | Multi-binary project `:project add/use` + `:mapfile`/`:subbin` | 58/60 | TODO |
| TypesInteraction / TypesVariables | Types pane (`:type`, `:apply`) + `:var type` | existing/58 | TODO |
| HexdumpRange | `:hexdump <addr> [len]` | 57 | TODO |
| Mark / Interval | `:bookmark`, `:flag` interval + Annotations modes | existing/58 | TODO |
| StringList | `Strings` pane filter + `:filter` | existing/56 | TODO |
| WriteCommands (base64/duplicate/inc/dec) | `:write base64|dup|inc|dec` + engine `write_ops` + MCP tools | 56/57 | TODO |
| GlibcHeapInfo / GlibcHeapBins / ArenaInfo | `Heap` pane sections + engine `heap_arena`/`heap` | 56/57 | TODO |
| basefind tool | `Basefind` pane + `:basefind` + MCP `basefind` | 57 | TODO |
| LayoutManager | Engine `layout` presets + `:layout <name>` + configured sidebar/content layout | 59 | TODO |
| About / VersionInfo / Welcome | About/Welcome overlays (`:about`, `:welcome`, `:version`) | existing/58 | TODO |
| RizinPlugins | `Plugins` pane + plugin host runtime commands | existing/60 | TODO |
| RizinTask / AsyncTask | `Tasks` pane + engine bounded task model | 56/60 | TODO |
| MultitypeFileSave | Multi-binary project save/load (`:project save/load`) | existing/60 | TODO |

## Preferences (`../cutter/src/dialogs/preferences`)

| Cutter preference page | blure equivalent | Wave | Status |
|---|---|---|---|
| Preferences | `Prefs` pane (categorized rows + edits) | 59 | TODO |
| AsmOptions | Config asm prefs (`syntax`, `show_bytes`) + Disassembly rendering | 59 | TODO |
| AppearanceOptions | Config appearance prefs + custom theme colors | 59 | TODO |
| GraphOptions | Config graph prefs (mode/max nodes) | 59 | TODO |
| InitializationFileEditor | `:init [path|reload]` bounded init-script viewer/editor | 59 | TODO |
| DebugOptions | Config debug prefs (verbose/status) | 59 | TODO |
| PluginsOptions | Config plugin prefs (auto-load/UI commands) | 59 | TODO |
| AnalysisOptions | Config analysis prefs (max functions/depth) + analysis clamp | 59 | TODO |
| ShortcutOptions | Custom keymap editing (`:keymap bind/unbind/reset`) + persisted bindings | 59 | TODO |
| SymbolsOptions | Config symbols prefs (demangle/show imports) + Symbols/Imports rendering | 59 | TODO |
| InterfaceOptions | Config interface prefs (compact/layout) + layout application | 59 | TODO |
| RizinConfigOptions | Native config keys via `:config get/set/list` (no rizin compat) | 59 | TODO |
| ColorThemeEdit | `:theme edit <role> <#rrggbb>` custom palette + reset | 59 | TODO |
| LayoutManager | Layout presets wide/tall/compact/focus + sidebar size | 59 | TODO |

## Core services (`../cutter/src/core`, `common/`, `plugins/`, `shortcuts/`)

| Cutter service | blure equivalent | Wave | Status |
|---|---|---|---|
| MainWindow orchestration | TUI app shell/panes/layout manager | existing/59 | TODO |
| CutterApplication / Main | `blure-tui` + `blure-mcp` entry points | existing | DONE |
| Configuration / TempConfig | `engine.config` + TUI config commands | existing/59 | TODO |
| RizinWrapper / RizinCpp / CutterJson | Engine API + `std.json` DTOs | existing | DONE |
| Sessions / DebugController | `protocol` + `engine.debug`/`blure.debug` | existing | DONE |
| ColorThemeWorker / themes | `engine.theme` + custom theme editor | existing/59 | TODO |
| ShortcutManager / DefaultShortcuts | `engine.keymap` + custom keymap editor | existing/59 | TODO |
| PluginManager | Native Blood plugin host/runtime + TUI/MCP tools | existing/60/61 | TODO |
| Python bindings | Replaced by MCP | existing | DONE |
| GUI-only (updater, crash reporter, HiDPI, QSvg) | Dropped (terminal UI) | n/a | DONE |
