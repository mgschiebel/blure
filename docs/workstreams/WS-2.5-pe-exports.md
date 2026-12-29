# WS-2.5 — PE export/import directory detail parser

## Goal
Parse PE32/PE32+ export and import data directories from loaded images into bounded entry
models: export names/ordinals/RVAs/forwarder strings, and imported DLL/function/ordinal detail.

## Background / references
- PE data directories: index 0 export (`IMAGE_EXPORT_DIRECTORY`), index 1 import
  (`IMAGE_IMPORT_DESCRIPTOR` array). Export: characteristics, TimeDateStamp, version, Name RVA,
  Base ordinal, NumberOfFunctions (AddressOfFunctions RVA array), NumberOfNames
  (AddressOfNames RVA, AddressOfNameOrdinals RVA). Import descriptor: OriginalFirstThunk,
  TimeDateStamp, ForwarderChain, Name RVA, FirstThunk; thunk entries high bit ordinal flag
  on 32-bit, bit 63 on PE32+.
- `packages/engine/pe.blood` loader (sections map file offsets), `packages/engine/pe_detail.blood`
  (RVA→file mapping helpers/primitives to follow), `packages/engine/pe_detail_tests.blood` for
  synthetic PE fixture style.

## File scope
- NEW `packages/engine/pe_exports.blood`
- NEW `packages/engine/pe_exports_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-exports.md` (this brief)

Must not edit `pe.blood`/`pe_detail.blood`, other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct PeExport {
    pub name: str           // empty when ordinal-only
    pub ordinal: u32
    pub rva: u32
    pub forwarder: str      // non-empty when RVA lies inside export directory range
}

@derive(Eq, Show)
pub struct PeImport {
    pub library: str
    pub name: str           // empty for import-by-ordinal
    pub ordinal: u32        // 0 when named
    pub thunk_rva: u32      // FirstThunk/OriginalFirstThunk IAT slot RVA
    pub delay: bool         // false for regular import directory
}

/// Parses PE export directory; returns empty for non-PE/truncated/invalid images.
pub fn pe_exports(img: Image) -> Vec<PeExport>
/// Parses regular PE import directory; returns empty for non-PE/missing/truncated.
pub fn pe_imports(img: Image) -> Vec<PeImport>
```
All reads bounds-checked against `img.data` and mapped through PE section headers; cap entries
(`shortcut:` comments e.g. 16384), cap strings (e.g. 4096), guard offset arithmetic overflow,
never trap. Handle both PE32 magic `0x10b` and PE32+ `0x20b` widths where straightforward;
document if only PE32+ is supported.

## Work items
1. Reuse/implement private safe PE header/section reader (e_lfanew, optional header magic,
   data directory count/bounds, RVA→file offset with section VirtualAddress/VirtualSize/
   SizeOfRawData/PointerToRawData) — keep self-contained or reuse same-namespace private
   helpers from `pe_detail.blood` if accessible; check visibility first.
2. `pe_exports`: validate export directory RVA/size; read NumberOfFunctions/NumberOfNames/Base;
   walk address/name/ordinal arrays with bounds; map name RVAs to bounded strings; compute
   ordinal = Base + index; detect forwarders when function RVA falls within export directory
   `[rva, rva+size)` and parse bounded forwarder string; include unnamed exports (ordinal only)
   deterministically.
3. `pe_imports`: walk import descriptor array until all-zero terminator; read library name
   string; walk thunk array until zero with width based on PE32/PE32+ (4/8 bytes); decode
   ordinal flag vs name thunk (RVA to `IMAGE_IMPORT_BY_NAME` hint u16 + NUL string); emit
   entries with thunk RVA; bounds/caps.
4. Tests synthesize minimal PE images: exports with named + ordinal-only entries + forwarder,
   empty export directory, imports with named + ordinal entries (64-bit), missing sections,
   non-PE image, truncated/overflowing offsets; assert names/ordinals/RVAs/forwarders/libraries/
   thunks and no traps.

## Acceptance tests
`packages/engine/pe_exports_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Delay-load imports, bound/tls/reloc directories, PE loader integration, MCP/TUI wiring.
