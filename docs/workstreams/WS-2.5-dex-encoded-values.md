# WS-2.5 — DEX encoded_value / annotation parsers

## Goal
Parse DEX `encoded_value` and `encoded_annotation` structures into bounded typed values and
annotations (used by class/method/field annotations and static initial values), for DEX
metadata inspection.

## Background / references
- DEX `encoded_value` format: header byte `value_arg` high 3 bits, `value_type` low 5 bits;
  value_type 0x00 BYTE (arg must 0), 0x02 SHORT, 0x03 CHAR, 0x04 INT, 0x06 LONG, 0x10 FLOAT,
  0x11 DOUBLE, 0x15 METHOD_TYPE, 0x16 METHOD_HANDLE, 0x17 STRING, 0x18 TYPE, 0x19 FIELD,
  0x1A METHOD, 0x1B ENUM, 0x1C ARRAY (encoded_array: uleb size + values), 0x1D ANNOTATION
  (encoded_annotation: type_idx uleb, size uleb, name_idx uleb + encoded_value pairs),
  0x1E NULL (arg 0), 0x1F BOOLEAN (arg selects 0/1). Numeric payload is `value_arg+1` bytes
  little-endian sign-extended for int/long/short/byte, zero-extended for char, raw IEEE bits
  for float/double; index types u32 uleb-style little-endian payload up to 4 bytes.
- DEX `annotation_set_item` (size u32 + annotation_off u32[] offsets into DEX data),
  `annotation_item` (visibility u8: 0 build/1 runtime/2 system + encoded_annotation),
  `annotations_directory_item` maybe optional; start with encoded_value/annotation and array
  parsing + annotation_item.
- `packages/engine/dex.blood` loader, `dex_try.blood`/`dex_debug.blood` bounded LEB style;
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dex_values.blood`
- NEW `packages/engine/dex_values_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-encoded-values.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum DexValueKind {
    Byte, Short, Char, Int, Long, Float, Double, MethodType, MethodHandle, String,
    Type, Field, Method, Enum, Array, Annotation, Null, Boolean, Unknown
}

@derive(Eq, Show)
pub struct DexAnnotation {
    pub visibility: u8,          // raw visibility byte for annotation_item; 0 for nested/value
    pub type_idx: u32,
    pub elements: Vec<DexAnnotationElement>,
}

@derive(Eq, Show)
pub struct DexAnnotationElement {
    pub name_idx: u32,
    pub value: DexValue,
}

@derive(Eq, Show)
pub struct DexValue {
    pub kind: DexValueKind,
    pub raw_type: u8,
    pub int_value: i64,         // for byte/short/char/int/long/boolean/enum/string/type/field/method/etc index
    pub string_value: str?      // avoid duplicate storage; keep raw bits/secondary fields documented
    pub raw_bits: u64,          // float/double raw bits, unsigned index values, boolean 0/1
    pub array: Vec<DexValue>,
    pub annotation: Option<DexAnnotation>, // nested annotation value
}

/// Parses one encoded_value starting at `at` in `data`, returning value + next offset.
pub fn parse_encoded_value(data: [u8], at: u64) -> Option<(DexValue, u64)>

/// Parses an encoded_array at `at` (uleb size then values).
pub fn parse_encoded_array(data: [u8], at: u64) -> Option<(Vec<DexValue>, u64)>

/// Parses an encoded_annotation at `at` (type_idx uleb, size uleb, name/values).
pub fn parse_encoded_annotation(data: [u8], at: u64) -> Option<(DexAnnotation, u64)>

/// Parses annotation_item at `at` (visibility byte + encoded_annotation).
pub fn parse_annotation_item(data: [u8], at: u64) -> Option<(DexAnnotation, u64)>
```
Keep structs clean (avoid unnecessary string_value field; only fields used; `@derive(Eq,Show)`
recursive Vec works; adjust DTO). Bounds/caps: max recursion depth (e.g. 32) for nested
arrays/annotations, max elements per array/annotation (e.g. 4096), max total nodes (e.g.
65536) to prevent hostile nesting; value_arg bounds (payload <= remaining, numeric sizeof
reasonableness e.g. byte arg 0; int/long arg 0..3/7; float arg 0..3; double 0..7; index types
payload <=4/8? document); sign extension for signed types; unknown value_type returns None or
Unknown value documented; truncated/invalid header/overlong payload -> `.None`, never traps.

## Work items
1. Define kinds/structs; implement header/payload decode with sign/zero extension/raw bits.
2. Implement recursive value/array/annotation/annotation_item parsers with depth/total caps;
   returns next offset exactly; malformed returns `.None`.
3. Tests hand-build encoded values for each scalar type (positive/negative boundary bytes
   args, char, float/double raw bits, boolean/null, index types), nested arrays/annotations,
   annotation_item visibility, multiple values sequential offset verification, truncated
   headers/payloads, bad value_arg/value_type, deep nesting cap, huge counts; assert kinds/
   values/offsets and no traps.

## Acceptance tests
`packages/engine/dex_values_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Applying annotations to DEX loader class/field/method objects, annotations_directory parsing,
DEX writer, MCP/TUI.
