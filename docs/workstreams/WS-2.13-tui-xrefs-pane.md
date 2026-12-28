# WS-2.13 — TUI xrefs pane

## Goal
Add an 8th TUI pane showing incoming cross-references to the current seek address, backed by
local analysis or a new remote daemon `/rpc/xrefs` endpoint, with Enter jumping to the source.

## File scope
- `packages/protocol/protocol.blood` (`XrefInfo`, `XrefsResponse`, `XrefsRequest`, conversion)
- `packages/blure.mcp/http_server.blood` (`POST /rpc/xrefs`)
- `packages/blure.tui/{command,remote,app,app_tests}.blood`
- `docs/*`, `README.md`

## Work items
1. Wire DTOs and `xrefs_to_from_analysis`; server endpoint returns xrefs whose `to == addr`.
2. Remote client `remote_xrefs` synced with disasm/read after seek changes.
3. Add `Pane.Xrefs` at index 7: key `8`, tab cycle mod 8, `pane xrefs`/`xref`/`r` aliases,
   sidebar/status/help hints; compact tab labels under 100 columns so 60-column layout fits.
4. Sidebar lists `from -> to kind`; Enter jumps to `from` and opens disassembly (or hexdump);
   mouse row click/activation and j/k scrolling work.
5. Headless test seeks to an analyzed xref destination, opens Xrefs, checks rendering and
   Enter jump; parser alias test; existing local/remote PTY scripts still pass (remote TUI
   now exercises `/rpc/xrefs` during sync).

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
Outgoing xrefs view, xref graph, filtering/sorting xrefs, annotations/rename, persistent tabs.
