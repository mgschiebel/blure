# WS-2.4 — Versioned ELF symbols combination helper

## Goal
Combine loaded `Image.symbols` with GNU symbol version tables (`elf_version.blood`) into
`VersionedSymbol` records with resolved version labels, default/base/hidden classification,
and a lookup helper by name.

## Background / references
- `packages/engine/elf_version.blood` (`parse_elf_versions`, `SymbolVersions { versyms,
  needs, defs }`, `symbol_version_name(v, idx)`; read exact semantics), `types.blood`
  (`Image`, `Symbol { name, addr, size, kind, bind, import }`), `elf_hash.blood`/`elf_notes.blood`
  style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_versioned_symbols.blood`
- NEW `packages/engine/elf_versioned_symbols_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-versioned-symbols.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct VersionedSymbol {
    pub name: str,
    pub addr: u64,
    pub size: u64,
    pub import: bool,
    pub version: str,         // resolved version label or "" when none/base? document
    pub version_index: u32,   // raw versym entry when available, 0xffff? use u16/u32 zero; document
    pub hidden: bool,         // versym hidden bit set (0x8000)
}

/// Pairs each `img.symbols[i]` with versym index `i` (ELF .dynsym order assumption documented;
/// if symbol count exceeds versym length, extra symbols get empty version/hidden false).
/// Returns entries in symbol order; empty for non-ELF/no symbols; never traps.
pub fn versioned_symbols(img: Image) -> Vec<VersionedSymbol>

/// Finds first versioned symbol matching name (optional version filter exact match when
/// non-empty; prefer defined over import? document; returns index/entry or None).
pub fn find_versioned_symbol(syms: [VersionedSymbol], name: str, version: str) -> Option<u64>
```
Semantics: call `parse_elf_versions(img)`; for i < versyms.len() raw index = versyms[i];
hidden = (raw & 0x8000) != 0; version = engine.symbol_version_name(versions, i) ?? ""; beware
symbol index vs versym index assumption (document limitation: assumes `img.symbols` starts
with dynamic symbols in versym order; consistent with loaders). `find_versioned_symbol` scans
and returns first index (linear scan acceptable, bounded; if version non-empty require exact
version match; prefer defined symbol? document and test first-match order; simpler first in
input order). Tests synthetic Image with `.gnu.version`/`.gnu.version_r`/`.gnu.version_d`/
`.dynstr` sections + symbols (imported with version need, defined with version def, hidden
bit, local/global index 0/1, out-of-range versym missing for extra symbol, no version tables,
non-ELF); assert version strings/hidden/version_index/flags and find helper matches/filter/
not-found.

## Work items
1. Implement pairing/lookup helpers per interface with bounds/documented assumptions.
2. Tests as above using existing elf_version test fixture patterns (hand-built sections).

## Acceptance tests
`packages/engine/elf_versioned_symbols_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Fixing loader symbol ordering, linked `sh_link` section header parsing, MCP/TUI wiring.
