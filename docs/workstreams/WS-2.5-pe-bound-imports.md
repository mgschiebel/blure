# WS-2.5 — PE bound-imports table parser

## Goal
Parse PE bound import descriptors (data directory index 11) into bounded entries: module name
forwarder chain/time-date stamp, forwarder refs (module + function name), used to inspect
pre-bound imports/DLL timestamps.

## Background / references
- PE bound import directory: array of `IMAGE_BOUND_IMPORT_DESCRIPTOR` (8 bytes: TimeDateStamp
  u32, OffsetModuleName u16, NumberOfModuleForwarderRefs u16), immediately followed by
  `NumberOfModuleForwarderRefs` `IMAGE_BOUND_FORWARDER_REF` entries (8 bytes each:
  TimeDateStamp u32, OffsetModuleName u16, Reserved u16). Array terminates at all-zero
  descriptor. `OffsetModuleName` is offset from the start of the bound import directory to a
  NUL-terminated module name string (bounded). Validate descriptor/forwarder/string offsets
  within directory size and file data; cap descriptors/forwarders/strings (e.g. 4096/4096/256).
- `packages/engine/pe_exports.blood`/`pe_delay_imports.blood` PE header/section/data dir
  helper style; tests synthetic PE fixture style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/pe_bound_imports.blood`
- NEW `packages/engine/pe_bound_imports_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-bound-imports.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct PeBoundImport {
    pub module: str,
    pub timestamp: u32,
    pub forwarders: Vec<PeBoundForwarder>,
}

@derive(Copy, Eq, Show)
pub struct PeBoundForwarder {
    pub timestamp: u32,
    pub module: str,       // str not Copy — do not derive Copy if field is str; use Eq,Show
}

/// Parses PE bound import directory; returns empty for non-PE/missing/malformed.
/// Malformed entries stop cleanly with partial entries; never traps.
pub fn pe_bound_imports(img: Image) -> Vec<PeBoundImport>
```
(Adjust derives appropriately: forwarder `module: str` cannot be Copy; use `@derive(Eq, Show)`.)
Implement self-contained/helper-reused PE header/data-directory RVA->file mapping; read data
directory index 11 RVA/size, map to file offset; walk descriptors with zero terminator check
(MUST check descriptor terminator BEFORE consuming forwarders; prevent infinite loops on
zero/malformed next offsets: descriptors are sequential fixed 8-byte then forwarder entries
attached directly, not offset-linked; calculate next descriptor offset = current + 8 +
8*NumberOfForwarderRefs with overflow/bounds checks; cap total descriptors/forwarders).
Module name offset relative to directory start; read NUL string bounded by remaining directory
size; name cannot be empty? accept/dedupe? preserve order; skip invalid descriptor? document
partial/stop behavior. Tests synthetic PE32+ image with 2 descriptors: one with 0 forwarders,
one with 2 forwarder refs (different timestamps/module names), zero terminator, trailing
bytes; name offset bounds edge, missing NUL/long string, truncated descriptor/forwarder, huge
forwarder count cap, zero-size dir, missing dir directory index, non-PE; assert fields and no
traps.

## Work items
1. PE directory mapping helper + bounded string reader.
2. Descriptor/forwarder walker with caps/overflow guards.
3. Tests as above.

## Acceptance tests
`packages/engine/pe_bound_imports_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Resolving bound addresses/IAT timestamp validation, loader/MCP/TUI integration.
