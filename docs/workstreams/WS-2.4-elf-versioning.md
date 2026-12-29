# WS-2.4 — ELF symbol versioning parser

## Goal
Parse ELF GNU symbol versioning sections (`.gnu.version`, `.gnu.version_d`, `.gnu.version_r`)
into a bounded, queryable model so ELF symbols can carry undefined/defined version labels.

## Background / references
- GNU ELF symbol versioning structures: `Elf64_Versym` (array of u16), `Verdef`/`Verdaux`
  (`.gnu.version_d`), `Verneed`/`Vernaux` (`.gnu.version_r`).
- `packages/engine/elf_notes.blood`, `packages/engine/types.blood` (`Image`, `Symbol`),
  `packages/engine/bin.blood` (`Image.section_at`).
- `docs/DECISIONS.md` (untrusted binary bytes, native Blood only), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_version.blood`
- NEW `packages/engine/elf_version_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-versioning.md` (this brief)

Must not edit shared engine files (`types.blood`, `elf64` loader files, `bin.blood`), MCP/TUI
packages, `README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.
Integration (attaching versions to `Symbol`s, MCP exposure) is left to the integrator.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct VersionNeedAux { pub name: str, pub hash: u32, pub flags: u16 }

@derive(Eq, Show)
pub struct VersionNeed {
    pub file: str
    pub version: u32
    pub aux: Vec<VersionNeedAux>
}

@derive(Eq, Show)
pub struct VersionDef {
    pub version: u32
    pub flags: u16
    pub names: Vec<str>   // names[0] is the version name, rest are parent versions
}

@derive(Eq, Show)
pub struct SymbolVersions {
    pub versyms: Vec<u16>          // raw `.gnu.version` entries
    pub needs: Vec<VersionNeed>
    pub defs: Vec<VersionDef>
}

/// Parses the version sections that exist in `img` (little-endian ELF64/ELF32).
/// Missing sections are skipped; malformed entries stop that section's parse without trapping.
pub fn parse_elf_versions(img: Image) -> SymbolVersions

/// Resolves the version label for symbol index `sym_idx`, e.g. "GLIBC_2.2.5",
/// "GLIBC_2.2.5(GLIBC_2.2)" for a def with parents, or "Base"/"local"/"hidden" verneed/versym
/// special indices (0, 1, >= 0x8000). Returns `.None` when out of range/no version table.
pub fn symbol_version_name(v: SymbolVersions, sym_idx: u64) -> Option<str>
```
Exact rules for hidden bit (`0x8000`), index 0/1 labels must be documented in the file header
comment and tested.

## Work items
1. Locate `.gnu.version`, `.gnu.version_d`, `.gnu.version_r` sections via `img.sections`,
   validating `offset/size` against `img.data` before reading (reuse section bounds checks).
2. `.gnu.version`: bounded little-endian u16 array capped at a sensible count (`shortcut:`
   comment); reject trailing odd byte gracefully.
3. `.gnu.version_r`: walk `Verneed` records (`vn_cnt`, `vn_file` string offset, `vn_aux`,
   `vn_next`) with cycle/progress bounds; parse linked `Vernaux` records (`vna_hash`,
   `vna_flags`, `vna_other`, `vna_name`, `vna_next`) with zero-offset termination guard.
4. `.gnu.version_d`: walk `Verdef` records (`vd_cnt`, `vd_flags`, `vd_ndx`, `vd_aux`, `vd_next`)
   and linked `Verdaux` names, same bounds guards.
5. String offsets are relative to the linked version section's `sh_link` string table; since
   `Image` has no section headers/sh_link, use the same bounded C-string reader over the
   section selected by name when it is one of `.dynstr`/`.strtab`, otherwise return empty
   name. Document this limitation in the header comment.
   `shortcut:` note if falling back to `.dynstr` for all three.
6. `symbol_version_name`: apply GNU versym rules (index 0 local, 1 global, hidden bit) and map
   verneed/verdef aux `index` (vna_other / vd_ndx) to names, formatting def parents in
   parentheses when present.
7. Tests build synthetic ELF images (sections + `.dynstr` bytes) directly as `Image` structs:
   one need record with two aux entries, one def with parent name, versym array lookup for
   local/global/hidden/versioned indices, missing sections, malformed/truncated/cyclic offsets.

## Acceptance tests
`packages/engine/elf_version_tests.blood` covering the cases above without traps.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Big-endian ELF, modifying `Symbol`/loader output, reading `sh_link` from raw ELF headers, MCP/TUI.
