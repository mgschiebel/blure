# WS-2.5 — PE detail parsers (debug/PDB, resources, base relocations)

## Goal
Add standalone parsers over loaded PE32+ images for debug-directory/PDB info, resource-tree
entries, and base relocation blocks, so PE detail can be surfaced without changing the loader.

## Background / references
- `packages/engine/pe.blood` (loads PE32+, maps sections with file offsets; existing tests build
  minimal synthetic PE bytes in `pe_tests.blood` / `formats_tests.blood`).
- PE/COFF spec: DataDirectory indices 5 (base reloc, IMAGE_DIRECTORY_ENTRY_BASERELOC) and 6
  (debug, IMAGE_DIRECTORY_ENTRY_DEBUG); resource tree (index 2) is a 3-level directory tree;
  CodeView `RSDS`/`NB10` PDB path and GUID/age.
- `docs/DECISIONS.md` (untrusted input), `docs/BLOOD_NOTES.md` (bounds checks, no `let mut`).

## File scope
- NEW `packages/engine/pe_detail.blood`
- NEW `packages/engine/pe_detail_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-detail.md` (this brief)

Must not edit `packages/engine/pe.blood`, other shared engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct PeDebugInfo {
    pub kind: u32          // IMAGE_DEBUG_TYPE_* value
    pub rva: u32
    pub size: u32
    pub pdb_path: str      // empty unless RSDS/NB10 parsed successfully
    pub guid_hex: str      // lowercase hex GUID for RSDS, empty otherwise
    pub age: u32
}

@derive(Eq, Show)
pub struct PeResource {
    pub type_id: u32       // integer ID when name_ok is true; 0 for named types (name holds it)
    pub name: str          // leaf name if named, else empty or "#<id>"
    pub language: u32
    pub rva: u32
    pub size: u32
    pub file_offset: u32   // mapped through PE section headers; 0 when unmappable
}

@derive(Copy, Eq, Show)
pub struct PeReloc {
    pub rva: u32
    pub kind: u16          // type field (e.g. 3 HIGHLOW, 10 DIR64)
}

pub fn pe_debug_info(img: Image) -> Vec<PeDebugInfo>
pub fn pe_resources(img: Image) -> Vec<PeResource>
pub fn pe_base_relocs(img: Image) -> Vec<PeReloc>
```
All functions must first confirm the image is PE (`img.info.format is .Pe`) and return empty
otherwise. Parse PE headers from `img.data` with explicit bounds checks and caps on counts
(`shortcut:` comments for caps such as 4096 debug entries/relocs/resources).

## Work items
1. Shared private PE header reader: `e_lfanew` safely, optional header magic `0x20b` (PE32+;
   also accept `0x10b` PE32 if straightforward), find data-directory array and read index 5/6/2
   RVA+size, map RVA → file offset using PE section headers (`VirtualAddress`,
   `SizeOfRawData`, `PointerToRawData`), returning `.None` for unmapped/overflowing ranges.
2. `pe_base_relocs`: walk 8-byte blocks `PageRVA`/`BlockSize`, each followed by u16 entries
   (type = high 4 bits, offset = low 12 bits), stop on zero/oversized/out-of-bounds blocks.
3. `pe_debug_info`: walk 28-byte `IMAGE_DEBUG_DIRECTORY` entries (Characteristics, TimeDateStamp,
   Major/MinorVersion, Type, SizeOfData, AddressOfRawData, PointerToRawData); support
   `PointerToRawData` (prefer it over RVA when valid within file), parse CodeView `RSDS` (GUID +
   age + NUL-terminated UTF-8-ish path bounded; format GUID hex) and `NB10` (signature, offset,
   timestamp, age, path).
4. `pe_resources`: walk resource directory tree (3 levels: type → name/id → language) from
   data-directory index 2 using relative offsets within the resource directory; guard depth
   (exactly 3 named levels, reject deeper recursion), entry counts, name offsets, data-entry
   bounds and cyclic/self-referencing offsets; map data-entry RVA through sections.
5. Malformed inputs: truncated headers, bad `e_lfanew`, directory outside file, bad section
   mapping, oversized `BlockSize`, truncated debug entry, missing NUL in PDB path, out-of-range
   resource offsets → return partial/empty, never trap.
6. Tests build minimal synthetic PE images (reuse/extend the style in `pe_tests.blood` without
   editing it) and assert parsed relocs (PAGE reloc + HIGHLOW/DIR64 entries), debug RSDS/NB10
   PDB paths/GUID/age, resource tree with named and ID entries/languages, non-PE image returns
   empty, and malformed cases.

## Acceptance tests
`packages/engine/pe_detail_tests.blood` covering the cases in items 5-6.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Import/export detail changes, TLS/DelayImport directories, PE32+ exception/unwind tables,
wiring into MCP/TUI or the loader.
