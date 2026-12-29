# WS-2.5 — PE delay-load imports parser

## Goal
Parse PE delay-load import descriptors (data directory index 13) into bounded entries with
DLL name, imported function name or ordinal, IAT/int thunk RVAs, and attribute flags.

## Background / references
- PE delay-load import descriptor (`ImgDelayDescr`) 32 bytes: `grAttrs` u32 (bit 0 = 1 means
  RVAs, bit 0=0 means VAs/old style; document), `rvaDLLName` u32, `rvaHmod` u32,
  `rvaIAT` u32, `rvaINT` u32, `rvaBoundIAT` u32, `rvaUnloadIAT` u32, `dwTimeStamp` u32.
  Descriptor array ends with all-zero descriptor. Name thunk entries: pointer-size values in
  INT/IAT: high bit set (bit 31 for PE32, bit 63 for PE32+) = import by ordinal (low 16 bits);
  else RVA of `IMAGE_IMPORT_BY_NAME` (u16 hint + NUL name). grAttrs bit0==0 means VAs; convert
  by subtracting `img.info.image_base` when possible or mapping directly if VA maps; document.
- `packages/engine/pe_exports.blood` (new import parser style, header/RVA mapping helpers),
  `pe_detail.blood`, `pe.blood`, tests synthetic fixture style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/pe_delay_imports.blood`
- NEW `packages/engine/pe_delay_imports_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-delay-imports.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct PeDelayImport {
    pub library: str,
    pub name: str,          // empty for ordinal import
    pub ordinal: u32,       // 0 when named
    pub thunk_rva: u32,     // INT/IAT slot RVA (mapped)
    pub iat_rva: u32,
    pub attributes: u32,    // raw grAttrs
    pub rva_mode: bool,     // (grAttrs & 1) != 0
}

/// Parses PE delay-load descriptors/imports; returns empty for non-PE/missing/malformed.
/// Never traps; caps descriptors/entries/strings; validates every offset against file data.
pub fn pe_delay_imports(img: Image) -> Vec<PeDelayImport>
```
Layout: 32/64-bit pointer width for name-thunk array entries determined by optional header
magic (PE32 vs PE32+); descriptors always 32 bytes with u32 fields (in delay-load v2 layout
old-style fields may be VA-sized? Use standard modern layout documented; if grAttrs bit0==0
treat fields as VA images and compute RVA = value - image_base when value >= base, else use
value as RVA; test both). Walk INT thunk array until zero; each entry maps slot RVA = rvaINT +
i*ptr_size; IAT slot = rvaIAT + i*ptr_size; name thunk RVA -> `IMAGE_IMPORT_BY_NAME` string;
ordinal high-bit flag (0x80000000 for PE32 or high 32 bits? In PE32+ thunk entries are u64;
ordinal flag bit is bit 63? PE spec: IMAGE_ORDINAL_FLAG64 = 0x8000000000000000, IMAGE_ORDINAL64
low 16 bits; for PE32 flag 0x80000000). Validate descriptors array bounds (cap descriptors
1024, entries per DLL 4096, strings max 4096); stop on zero descriptor or invalid; skip bad
DLL/thunk entries gracefully? Document skip/stop. Tests synthetic PE32+ and PE32 images:
RVA-mode and VA-mode descriptors, named + ordinal imports, multiple DLLs, zero terminator,
truncated descriptor/thunk/name, missing directory, non-PE, bad attrs/high bits/overflow;
assert fields and no traps.

## Work items
1. Shared PE header/RVA mapping helpers (same-namespace reuse if accessible; otherwise
   self-contained like pe_exports).
2. Parse directory index 13 descriptors + INT/IAT thunk arrays for named/ordinal imports,
   VA/RVA modes, caps/bounds.
3. Tests as above.

## Acceptance tests
`packages/engine/pe_delay_imports_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Delay-load helper stubs/unload semantics, bound delay imports, loader/MCP/TUI integration.
