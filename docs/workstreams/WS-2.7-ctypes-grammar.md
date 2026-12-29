# WS-2.7 — C type parser grammar extension

## Goal
Extend the existing pure-Blood C type parser (`packages/engine/ctypes.blood`) with function
pointers, anonymous/nested structs and unions, forward typedefs, enum constants, qualifiers
and common integer type spellings while keeping the existing public API and structs stable.

## Background / references
- `packages/engine/ctypes.blood`: `TypeKind`, `TypeField { name, ty, offset }`,
  `TypeDef { name, kind, size, align, fields }`, `TypeParseError { message, offset }`,
  `parse_c_types(src)`.
- `packages/engine/ctypes_tests.blood` existing tests and LP64 layout rules.
- `packages/blure.mcp/types_tools.blood` and `packages/blure.tui/app.blood` consume `TypeDef`
  and `TypeField`; do not change those public structs' fields (keep MCP/TUI compiling without
  edits).
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md` (untrusted input, bounds checks).

## File scope
- `packages/engine/ctypes.blood` (edit existing)
- `packages/engine/ctypes_tests.blood` (edit existing; keep all existing tests passing)
- NEW `docs/workstreams/WS-2.7-ctypes-grammar.md` (this brief)

Must not edit other engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken or delete existing tests.

## Interfaces
Keep the existing interface unchanged:
```blood
pub fn parse_c_types(src: str) -> Result<Vec<TypeDef>, TypeParseError>
```
Represent richer types through the existing `ty` string (e.g. `int (*)(int)`, `int [4]`,
`unsigned long`, nested/anon struct field types) and `TypeDef`/`TypeField` entries, with no
new mandatory fields on the public structs. A helper/extra alias definition in `fields` is
acceptable when needed (document representation in the module header comment).

## Work items
1. Function pointer declarations: parse `ret (*name)(params)`, `ret (*)(params)`, pointers to
   functions with multiple parameters and `void` params, and function-pointer typedefs; store
   field `ty` with a readable normalized form (e.g. `int (*)(int, char *)`), compute size 8 and
   align 8 on LP64. Malformed/missing `)` returns `TypeParseError` with offset.
2. Anonymous and nested struct/union definitions: `struct Outer { struct { int a; int b; } inner; int c; };`
   and anonymous `struct { int x; } anon;` members; flatten layout offsets correctly (nested
   struct alignment/size rules), and handle named inner definitions where practical. Named
   structs/unions/enums without body (`struct Foo;`) parse as forward declarations or aliases
   without trapping.
3. Forward typedefs and typedef chains: `typedef struct Node Node;`, `typedef Node *NodePtr;`,
   `typedef unsigned long ulong;`, repeated/duplicate typedef handling; resolve aliases to
   sizes/alignments in LP64 layering when possible, otherwise keep alias entries with size 0
   and document.
4. Enum parsing: `enum Color { RED, GREEN = 5, BLUE };` accepts optional values/commas/trailing
   comma; store enum definition with size/align 4 and either fields for constants or alias
   representation (document; keep existing enum tests passing).
5. Qualifiers and integer spellings: `const`, `volatile`, `restrict`, `signed`, `unsigned`,
   `short`, `long`, `long long`, `size_t`/`ssize_t`/`uint8_t`..`uint64_t`/`int8_t`..`int64_t`
   mapped to LP64 sizes (add typedefs/aliases or primitive sizes as existing parser does).
   Reject invalid/unterminated declarations at trust boundary with `TypeParseError`.
6. Bitfields: if straightforward, parse `unsigned x : 3;` syntactically and lay out as a
   normal-sized field (document approximation); if not straightforward, skip only bitfield
   specifiers cleanly and document `shortcut:` — must not crash or misparse the rest.
7. Add regression tests for each item and malformed cases (unterminated block, missing
   semicolon, bad function pointer, empty member name, deeply nested caps). Keep all existing
   tests passing.

## Acceptance tests
Expanded `packages/engine/ctypes_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Full C11 grammar (attributes, `_Atomic`, complex declarators, VLAs), actual struct layout for
bitfield packing widths, MCP/TUI display changes, persistence.
