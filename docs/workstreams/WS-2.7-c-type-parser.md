# WS-2.7 — C type parser foundation

## Goal
Parse a practical subset of C type declarations in pure Blood: structs/unions with LP64
field offsets, enums, typedef aliases, primitive/pointer/array types, returning structured
`TypeDef`/`TypeField` models with parse errors carrying offsets.

## File scope
- `packages/engine/ctypes.blood` (new), `ctypes_tests.blood` (new)
- `docs/*`

## Work items
1. Cursor/lexer helpers: whitespace and `//`/`/* */` comments, identifiers, decimal/hex
   numbers, bounds-safe string slicing.
2. Parse top-level `struct`/`union` bodies (tag or `typedef` alias), layout fields with
   `align_up`, field `TypeField { name, ty, offset }`; union offsets 0 and max-size alignment.
3. Parse `enum` enumerators (implicit/explicit values stored as offsets), `typedef` aliases,
   primitive keywords and common fixed-width typedef names, pointers (`*`) and array suffixes
   (`[N]`/`[]`), self-referential struct tag pointers, and reject unknown types/malformed
   input with `TypeParseError { message, offset }`.
4. Expose `TypeKind`, `TypeField`, `TypeDef`, `TypeParseError`, `parse_c_types(src)`.

## Acceptance tests
Synthetic structs (padding/alignment), arrays, self-referential pointer typedefs, alias and
enum values, plus malformed declarations returning `.Err` without traps.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries, run both PTY scripts.

## Out of scope
MCP `parse_type`/`list_types`/`apply_type` tools, TUI types pane, function pointers, bitfields,
anonymous/nested structs, unions in fully arbitrary forms, typedef forward declarations,
complete C11 declarator grammar, DWARF/PDB type import.
