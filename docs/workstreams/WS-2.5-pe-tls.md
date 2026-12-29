# WS-2.5 — PE TLS directory parser foundation

## Goal
Parse PE32/PE32+ TLS data directory (index 9) from loaded images: raw data address/size,
index address, callbacks array addresses and bounded callback list.

## Background / references
- `IMAGE_TLS_DIRECTORY32` / `IMAGE_TLS_DIRECTORY64` layout:
  32-bit: StartAddressOfRawData u32, EndAddressOfRawData u32, AddressOfIndex u32,
  AddressOfCallBacks u32, SizeOfZeroFill u32, Characteristics u32 (24 bytes);
  64-bit: same fields u64 for first four + u32 SizeOfZeroFill + u32 Characteristics (40 bytes).
- TLS directory is VA-based (not RVA) in PE loader semantics: values are preferred image base
  + RVA; compare with `img.info.image_base`? PE loader may set image_base; if values < base or
  unmapped, fall back to treating as RVA/virtual with documented heuristic; map to file offsets
  via PE section headers like `pe_detail.blood` (RVA -> file offset).
- `packages/engine/pe.blood`, `pe_detail.blood`, `pe_exports.blood` for PE header/section
  helper style; `pe_detail_tests.blood` synthetic fixture style; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/pe_tls.blood`
- NEW `packages/engine/pe_tls_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-tls.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct PeTls {
    pub raw_start: u64      // virtual address of raw TLS data (or 0)
    pub raw_end: u64
    pub index_addr: u64
    pub callbacks_addr: u64
    pub zero_fill: u32
    pub characteristics: u32
    pub callbacks: Vec<u64> // non-zero callback VAs in order (bounded; empty on invalid)
    pub raw_offset: Option<u64> // file offset mapped from raw_start when available
    pub raw_size: u64
}

/// Parses PE TLS directory + callback pointers from a loaded PE image.
/// Returns `.None` for non-PE/missing/truncated/invalid directory without trapping.
pub fn parse_pe_tls(img: Image) -> Option<PeTls>
```
Bounds/caps: header/data directory bounds via PE header reader; validate DataDirectory index 9
RVA/size; map directory RVA -> file offset; read 32 vs 64-bit struct by optional header magic;
callback array read at callbacks VA mapped through sections (accept within file image or
mapped section; if unmappable return empty callbacks, not error); cap callbacks (e.g. 1024)
and stop at zero terminator / unmapped / max; guard address+size/multiply overflow; string-free
so no hostile string loops. Never trap.

## Work items
1. Implement self-contained/get same-namespace PE header + RVA-to-file mapping helpers (check
   pe_detail.blood visibility; avoid editing it).
2. Parse TLS directory index 9 fields for PE32/PE32+; handle VA-vs-RVA heuristics:
   if value >= image_base and base != 0, try subtract base for mapping; else try value as RVA;
   document exact rule and test both.
3. Read callback pointer array element width 4/8 by PE class; map each VA/RVA to see if zero
   terminator, stop at first zero; cap and collect non-zero values; compute raw_offset/size if
   raw range mappable.
4. Tests synthesize minimal PE32+ (and PE32 if easy) images: TLS dir + callbacks array with two
   callbacks + zero terminator, VA-based values vs RVA-based values, zero-fill/characteristics,
   unmapped callbacks, truncated dir, missing data dir, non-PE image, huge counts/addresses;
   assert fields/callbacks/raw_offset and no traps.

## Acceptance tests
`packages/engine/pe_tls_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
TLS initialization semantics, delay-loaded TLS, wiring into loader/MCP/TUI, resource TLS
resources.
