# WS-2.5 — DEX map_list parser

## Goal
Parse DEX `map_list` (at `header.map_off`) into bounded section/item records: item type code,
item size/count, offset, and canonical type name, enabling DEX layout inspection.

## Background / references
- DEX `map_list`: u32 size, then `size` entries of `map_item` (u16 type, u16 unused,
  u32 size, u32 offset). Type codes: 0x0000 header_item, 0x0001 string_id_item, 0x0002
  type_id_item, 0x0003 proto_id_item, 0x0004 field_id_item, 0x0005 method_id_item,
  0x0006 class_def_item, 0x0007 call_site_id_item, 0x0008 method_handle_item, 0x1000
  map_list, 0x1001 type_list, 0x1002 annotation_set_ref_list, 0x1003 annotation_set_item,
  0x2000 class_data_item, 0x2001 code_item, 0x2002 string_data_item, 0x2003 debug_info_item,
  0x2004 annotation_item, 0x2005 encoded_array_item, 0x2006 annotations_directory_item.
- `packages/engine/dex.blood` loader, `dex_header.blood` header fields (`map_off`),
  `dex_annotations_dir.blood`/`dex_values.blood` styles; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dex_map_list.blood`
- NEW `packages/engine/dex_map_list_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-map-list.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct DexMapItem {
    pub kind: u16,
    pub size: u32,
    pub offset: u32,
}

@derive(Eq, Show)
pub struct DexMapItemNamed {
    pub kind: u16,
    pub kind_name: str,      // canonical name or "0x<hex>" fallback
    pub size: u32,
    pub offset: u32,
}

/// Parses map_list at `at` in `data`; `.None` when short/malformed; stops at cap/truncation
/// returning partial? Prefer Option<Vec<DexMapItemNamed>>: None on header/short/overflow,
/// partial entries if truncated mid-list? Document (recommend None for bad size overflow;
/// stop/partial vector on truncation—test matches).
pub fn parse_dex_map_list(data: [u8], at: u64) -> Option<Vec<DexMapItemNamed>>

/// Canonical item type name for known DEX map type codes; unknown -> "0x<hex>" lowercase.
pub fn dex_map_kind_name(kind: u16) -> str
```
Caps: max entries (e.g. 4096 or 65536), size field cap/bounds validation (`size` count can be
huge; validate entry array fits within remaining bytes `size*12 <= remaining` with overflow-safe
math before loop; or stop at remaining); zero size accepted -> empty; duplicate kinds/offsets
allowed preserved input order; unknown type codes named hex; never traps. Tests hand-build DEX
map_list bytes (size 0, one header item, multiple known/unknown kinds, max/truncated arrays,
overflow size arithmetic, short header, empty data, offset into buffer nonzero) and kind name
mapping for all listed/unknown codes; assert entries/names/order/Option and no traps. Also add
convenience `dex_map_list(img)`? Image has data; could lookup header map_off via
`parse_dex_header` then parse img.data; if straightforward add `pub fn dex_map_list(img: Image)
-> Option<Vec<DexMapItemNamed>>` (parse header; non-DEX/None). Include tests synthetic Image.

## Work items
1. Implement kind name mapping/table + parser with bounds/caps/overflow-safe size validation.
2. Add image helper using `parse_dex_header`/`map_off` if straightforward and bounded.
3. Tests as above.

## Acceptance tests
`packages/engine/dex_map_list_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Validating each map item count against section sizes/overlaps, DEX loader integration,
MCP/TUI.
