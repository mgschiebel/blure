# WS-2.15 — MCP tools: ELF TLS and DEX map list

## Goal
Expose `elf_tls` and `dex_map_list` engine helpers via MCP, continuing the recent-module
tool catalog.

## Background / references
- `packages/engine/elf_tls.blood` (`elf_tls(img) -> Option<ElfTlsInfo { offset, vaddr,
  filesz, memsz, align, flags, template }>`), `packages/engine/dex_map_list.blood`
  (`dex_map_list(img) -> Option<Vec<DexMapItemNamed { kind, kind_name, size, offset }>>`; read
  exact signatures/names first).
- `packages/blure.mcp/tools_extra.blood`/`tools.blood`/`catalog.blood`/`tools_tests.blood`;
  README/ARCH counts/list. `docs/BLOOD_NOTES.md`.

## File scope
- `packages/blure.mcp/tools_extra.blood`
- `packages/blure.mcp/tools.blood`
- `packages/blure.mcp/catalog.blood`
- `packages/blure.mcp/tools_tests.blood`
- `README.md`
- `docs/ARCHITECTURE.md`
- NEW `docs/workstreams/WS-2.15-mcp-wave23-tools.md` (this brief)

Must not edit engine/TUI/protocol/handoff or other files. Do not weaken tests.

## Tools (no-arg, require open binary; error "no binary open; call open first")
1. `elf_tls`: call engine.elf_tls(img); if None return JSON `{found:false}`; Some -> `{found:true,
   offset, vaddr, filesz, memsz, align, flags, template_hex}` (use hex for template bytes;
   check field names).
2. `dex_map_list`: if format not .Dex error "not a DEX image"; call engine.dex_map_list(img);
   None -> error "cannot parse DEX map list"; Some items -> `{items:[{kind,kind_name,size,
   offset}]}`.
Add schemas/entries/dispatch and test in tools_tests.blood on /bin/ls: no-binary errors for
both; elf_tls on /bin/ls (likely found or not -> assert JSON top-level key `found`); dex_map_list
on /bin/ls returns "not a DEX image"; malformed args (if any extra fields rejected? no-arg tools
use empty_object). If easy, add a synthetic ELF/DEX temp file test verifying non-empty JSON
(optional). Update README tool count 109 -> 111 and list; docs/ARCHITECTURE counts/rows. Run
`blood check && blood lint && blood test`, build binaries.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Raw header/section editing tools, mutating tools, protocol changes.
