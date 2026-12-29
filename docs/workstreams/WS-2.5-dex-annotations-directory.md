# WS-2.5 — DEX annotations directory parser

## Goal
Parse DEX `annotations_directory_item`, `annotation_set_item`, and `annotation_set_ref_list`
structures using the new `dex_values.blood` annotation parser, exposing per-class/method/field
annotation sets in bounded models.

## Background / references
- `packages/engine/dex_values.blood` (`parse_annotation_item`, `DexAnnotation`; read exact
  API/struct fields; reuse rather than duplicate encoded_annotation parsing),
  `packages/engine/dex.blood` loader, `dex_try.blood`/`dex_debug.blood` LEB/bounds style;
  `docs/BLOOD_NOTES.md`.
- DEX `annotations_directory_item` layout: class_annotations_off u32, fields_size u32,
  annotated_methods_size u32, annotated_parameters_size u32, then:
  field_annotation entries (field_idx u32, annotations_off u32) x fields_size;
  method_annotation entries (method_idx u32, annotations_off u32) x methods_size;
  parameter_annotation entries (method_idx u32, annotations_off u32) x parameters_size.
  `annotation_set_item`: size u32 + annotation_off u32[size] (values are offsets from start of
  DEX file to `annotation_item`). `annotation_set_ref_list`: size u32 + list entries
  (annotation_set_item offset u32) for parameters.
- Need data buffer with base offsets: functions take full DEX bytes + directory offset (and
  resolve annotation_item offsets relative to DEX start); tests hand-build buffer.

## File scope
- NEW `packages/engine/dex_annotations_dir.blood`
- NEW `packages/engine/dex_annotations_dir_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-annotations-directory.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DexAnnotationRef {
    pub idx: u32,                  // field/method idx or parameter method_idx
    pub annotations_off: u32,      // offset to annotation_set_item for fields/methods;
                                   // for parameters offset to annotation_set_ref_list
}

@derive(Eq, Show)
pub struct DexAnnotationsDirectory {
    pub class_annotations_off: u32,
    pub fields: Vec<DexAnnotationRef>,
    pub methods: Vec<DexAnnotationRef>,
    pub parameters: Vec<DexAnnotationRef>,
}

/// Parses directory header + fixed entry tables at `at` in full DEX `data`.
pub fn parse_annotations_directory(data: [u8], at: u64) -> Option<DexAnnotationsDirectory>

/// Parses annotation_set_item at `at`: list of resolved annotation_item offsets and decoded
/// annotations (items at offsets from DEX start; malformed individual item skipped/None —
/// document behavior; bounded caps).
pub fn parse_annotation_set(data: [u8], at: u64) -> Option<Vec<DexAnnotation>>

/// Parses annotation_set_ref_list at `at`: each entry points to annotation_set_item offset;
/// returns per-parameter annotation sets (empty sets allowed).
pub fn parse_annotation_set_ref_list(data: [u8], at: u64) -> Option<Vec<Vec<DexAnnotation>>>
```
Caps: max directory entries per list (e.g. 65536), max annotations per set (e.g. 4096), max
sets/params; bounds-check every offset against data.len() and overflow safe; use
`parse_annotation_item` for item decode (visibility parsed); malformed item offset -> return
None for set/stop? Document: if any offset out of bounds stop parse returning what decoded or
None for whole set—pick deterministic (recommend stop set and return partial; tests match).
Need parse annotation item multiple times (each annotation_off points to annotation_item with
visibility byte); use dex_values parser. Note if `dex_values.blood` isn't detailed enough
(visibility handling), adapt wrapper but do not edit it.

## Work items
1. Implement directory/entry parsing; set/ref-list/annotation decode via dex_values;
   bounds/caps/offset resolution relative to DEX start (document `at` vs offsets).
2. Tests hand-build synthetic DEX byte buffers with annotation_item bytes + annotation_set_item
   + ref_list + directory with class/field/method/parameter entries (counts 0/1/2), multiple
   annotations per set, bad offsets, truncated headers/tables, huge counts/caps, empty set,
   shared sets; assert refs/annotations/values/offsets and no traps.

## Acceptance tests
`packages/engine/dex_annotations_dir_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Applying annotations to DEX loader objects, resolving string/type/field names, MCP/TUI.
