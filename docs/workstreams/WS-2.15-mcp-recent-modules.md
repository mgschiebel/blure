# WS-2.15 — MCP tools for recent parser modules

## Goal
Expose recently added engine parsers as read-only MCP tools: Mach-O rebase/lazy/weak binds,
PE load config/TLS/delay imports/bound imports, ELF GNU properties/RELR addresses, DWARF
ranges/location lists, and MSVC RTTI descriptors.

## Background / references
- Engine modules (read exact struct/function names before writing):
  `macho_rebase.blood` (`macho_rebases`), `macho_bind_extra.blood` (`macho_lazy_binds`,
  `macho_weak_binds`), `pe_load_config.blood` (`parse_pe_load_config`), `pe_tls.blood`
  (`parse_pe_tls`), `pe_delay_imports.blood` (`pe_delay_imports`), `pe_bound_imports.blood`
  (`pe_bound_imports`), `elf_gnu_property.blood` (`elf_gnu_properties`), `elf_relr.blood`
  (`elf_relr_addresses`), `dwarf_ranges.blood` (`debug_ranges_sections`), `dwarf_loclists.blood`
  (`debug_locations_sections`), `msvc_rtti.blood` (`find_msvc_type_descriptors`).
- `packages/blure.mcp/tools_extra.blood`/`tools.blood`/`catalog.blood`/`tools_tests.blood`
  existing style (DTOs, `mcp.Schema.empty_object()` no-arg tools, no-binary errors); README and
  docs/ARCHITECTURE tool counts/list.
- `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.mcp/tools_extra.blood`
- `packages/blure.mcp/tools.blood`
- `packages/blure.mcp/catalog.blood`
- `packages/blure.mcp/tools_tests.blood`
- `README.md`
- `docs/ARCHITECTURE.md`
- NEW `docs/workstreams/WS-2.15-mcp-recent-modules.md` (this brief)

Must not edit engine/TUI/protocol packages, `handoff.md`, or other files. Do not weaken tests.

## Tools to add (all no-arg, require open binary, error "no binary open; call open first")
1. `macho_rebases` -> `{rebases:[{segment_index,segment_offset,rebase_type}]}`
2. `macho_lazy_binds` -> `{binds:[MachoBind fields]}` (reuse existing MachoBind DTO shape)
3. `macho_weak_binds` -> `{binds:[...]}`
4. `pe_load_config` -> if `parse_pe_load_config(img)` `.Some(lc)` return `{config:{...fields}}` or
   error "no PE load config"; choose structured `{present: bool, config:{...}}` with zeros when
   absent? Document in description; recommend `{found: bool, config:{...}}` so non-PE/absent is
   empty zero object rather than error.
5. `pe_tls` -> `{found: bool, tls:{...}}` (None -> found false zeros/empty callbacks).
6. `pe_delay_imports` -> `{imports:[{library,name,ordinal,thunk_rva,iat_rva,attributes,rva_mode}]}`
7. `pe_bound_imports` -> `{modules:[{module,timestamp,forwarders:[{timestamp,module}]}]}`
8. `elf_gnu_properties` -> DTO matching `GnuProperties` (`properties` list kind/datasz/value/name/
   flags + booleans) with empty object for non-ELF.
9. `elf_relr` -> `{addresses: Vec<u64>}`
10. `dwarf_ranges` -> `{ranges:[{start,end}]}`
11. `dwarf_locations` -> `{locations:[{start,end,expr_hex,is_default}]}`
12. `list_msvc_rtti` -> `{classes:[{addr,raw_name,kind,name}]}`
Add catalog schemas/entries, dispatch arms, and one combined test in tools_tests.blood on
/bin/ls checking catalog/list contains all tool names, no-binary errors for a representative
set (all 12 ideally), and JSON keys on /bin/ls for all 12 (arrays/objects may be empty/zero;
assert top-level keys and `found` booleans exist). Update README tool count 88 -> 100 and list;
docs/ARCHITECTURE counts/rows. Run `blood check && blood lint && blood test`, build binaries.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Live debug/ptrace integration, mutating tools, additional protocol DTOs.
