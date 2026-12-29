# WS-2.15 — MCP tools for pseudo-C, DWARF lookup, type formatter, x86 flags

## Goal
Expose the newest engine helpers through MCP: `pseudocode` (render function pseudo-C at an
address), `dwarf_addr` (DWARF line/file/function lookup), `format_type` (format parsed session
type as C declaration), and `x86_flags` (flag effects for instruction at an address).

## Background / references
- Engine modules (read exact interfaces first):
  `packages/engine/pseudocode.blood` (`render_x86_at`, `render_x86_function`,
  `function_summary`), `packages/engine/dwarf_lookup.blood` (`lookup_dwarf_addr`,
  `DwarfAddrInfo`), `packages/engine/ctype_format.blood` (`format_c_type`,
  `format_c_type_summary`), `packages/engine/x86_flags.blood` (`x86_flag_effects`,
  `FlagEffects`, `FlagEffect`), `arch.blood` (`decode_x86_64`), `anal.blood` (`analyze`),
  `ctypes.blood` (`TypeDef`).
- `packages/blure.mcp/tools_extra.blood`/`tools.blood`/`catalog.blood`/`tools_tests.blood`
  style (strict arg structs, DTOs, errors, tests); `types_tools.blood`/`state.blood`
  (`Server.types` session type store); README/ARCH tool counts/list.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.mcp/tools_extra.blood`
- `packages/blure.mcp/tools.blood`
- `packages/blure.mcp/catalog.blood`
- `packages/blure.mcp/tools_tests.blood`
- `README.md`
- `docs/ARCHITECTURE.md`
- NEW `docs/workstreams/WS-2.15-mcp-wave18-tools.md` (this brief)

Must not edit engine/TUI/protocol/handoff or other files. Do not weaken tests.

## Tools (all require open binary except format_type session-only? document)
1. `pseudocode` args optional `{addr: u64}` (default s.seek): if arch not x86-64 return error
   "pseudocode is only implemented for x86-64"; analysis=engine.analyze(img); text =
   engine.render_x86_at(img, analysis, addr) or error "no function at 0x..."; return JSON
   `{addr, function_addr?, text}` (derive addr from function at addr if available; keep
   fields documented). Text result could be structured `{text}`; use structured for
   consistency with tools.
2. `dwarf_addr` args `{addr: u64}`: return `{addr, file, file_index, line, function,
   func_low_pc, unit_name}` matching `engine.lookup_dwarf_addr`.
3. `format_type` args `{name: str}`: look up `name` in `s.types` (session parsed types); `.None`
   -> error "no such type: <name>"; return `{name, text, summary}` from ctype_format; works
   without open binary (session-level); strict args.
4. `x86_flags` args optional `{addr: u64}` (default s.seek): require x86-64 arch; read up to
   15 bytes via `img.read_upto(addr, 15)`, decode_x86_64 or error "cannot decode instruction
   at 0x..."; effects = x86_flag_effects(insn); return JSON `{addr, mnemonic, operands,
   cf, pf, af, zf, sf, of}` each effect as lowercase name ("unchanged","modified","cleared",
   "set","undefined","conditional"); document mapping in handler.
Add catalog schemas/entries, dispatch arms, and tests in tools_tests.blood: for each tool on
/bin/ls (pseudocode at seek/entry works and contains "{"/lines or error? entry /bin/ls should be
x86-64 function maybe analyze discovers; if not pick address from analyze functions in test;
dwarf_addr keys; format_type after parse_type struct -> text contains "struct"/field and
summary; x86_flags at seek -> effect strings; no-binary errors; malformed args; missing type
error; non-x86 error for pseudocode/x86_flags perhaps via existing minimal DEX test style or
optional). Update README tool count 100 -> 104 and list, docs/ARCHITECTURE counts/rows. Run
`blood check && blood lint && blood test`, build binaries.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Editing engine helpers, mutating session types beyond existing parse/apply, remote streaming.
