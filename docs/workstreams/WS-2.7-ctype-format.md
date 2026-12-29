# WS-2.7 — C type declaration formatter

## Goal
Add a pure formatter that renders `engine.TypeDef`/`TypeField` models back into readable C
declaration strings (with layout comments for offsets), for TUI/MCP/decompiler display.

## Background / references
- `packages/engine/ctypes.blood`: `TypeKind` (Primitive/Struct/Union/Enum/Alias), `TypeField
  { name, ty, offset }`, `TypeDef { name, kind, size, align, fields }`, `parse_c_types`.
- `packages/blure.mcp/types_tools.blood` (`TypeFieldOut`/`TypeOut`, kind names, applied listing)
  and `packages/blure.tui/app.blood` Types pane display for style; `ctypes_tests.blood` fixtures.
- `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/ctype_format.blood`
- NEW `packages/engine/ctype_format_tests.blood`
- NEW `docs/workstreams/WS-2.7-ctype-format.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Renders one TypeDef as a multi-line C declaration:
/// - struct/union: `struct <name> {` + `    <ty> <name>; // +0x<offset hex>` per field + `};`
/// - enum: `enum <name> { ... }` (fields rendered as `<name> = <offset>?`; document fields
///   meaning from parser: if enum fields hold constants/values use them or names only)
/// - alias/primitive: `typedef <ty> <name>;` or `<kind> <name>` fallback; names empty ->
///   "anonymous".
/// Bounded: long names/types capped (e.g. 512 bytes each), field count cap, output length cap;
/// malformed/empty fields produce deterministic readable text, never traps.
pub fn format_c_type(t: TypeDef) -> str

/// Renders all typedefs joined by a blank line in input order (bounded count/output).
pub fn format_c_types(types: [TypeDef]) -> str

/// One-line summary: `struct Pair size=8 align=4 fields=2` (kind lowercase, names/empty
/// documented); useful status headers.
pub fn format_c_type_summary(t: TypeDef) -> str
```
Escape/control characters in names/types: replace control bytes with `?` or reject/sanitize
so output cannot contain raw terminal control sequences beyond newline/indent (document/test);
preserve UTF-8 printable text; no trailing whitespace required; deterministic.

## Work items
1. Implement sanitizer (control chars/newlines in names/types -> space or `?`), size/field/
   output caps.
2. Implement struct/union/enum/alias/primitive formatting per interface; offset comment format
   exactly documented (`// +0x0` etc.) and test; alignment/size not necessarily repeated.
3. Implement summary + multi-type join.
4. Tests: parse a representative C source via `engine.parse_c_types` and format results
   (struct with fields/pointers/arrays, union, nested struct field, enum values, typedef alias,
   function pointer field, bitfield field if parser emits), assert exact strings and offset
   comments; empty type/fields/anonymous names; very long name/type/field list truncated with
   `shortcut:` cap; control chars sanitized; empty list; no traps.

## Acceptance tests
`packages/engine/ctype_format_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Re-parsing/pretty-printing from raw C source, bitfield bit offsets refactoring, MCP/TUI wiring.
