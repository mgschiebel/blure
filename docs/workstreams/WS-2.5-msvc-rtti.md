# WS-2.5 — MSVC RTTI type-descriptor scanner

## Goal
Recover MSVC C++ class names from RTTI type descriptor structures embedded in PE/COFF images
(or any mapped image), without full RTTI hierarchy parsing: find `_TypeDescriptor` records and
extract their `.?AV...@@` class names into a sorted deduplicated list.

## Background / references
- MSVC `_TypeDescriptor` layout (x64/x86): pointer to `type_info` vtable (ptr-size), spare
  pointer (ptr-size), then NUL-terminated mangled name starting with `.?AV` (class), `.?AU`
  (struct), `.?AW4` (enum) followed by decorated name ending `@@` and NUL. Type descriptors are
  typically referenced from vtables/CompleteObjectLocators; scanning mapped non-NOBITS sections
  for NUL-terminated strings starting `.?AV`/`.?AU`/`.?AW4` after a plausible 2-pointer header
  is a bounded, practical recovery approach (document false-positive rules).
- `packages/engine/pe.blood`/`pe_detail.blood`/`rtti.blood` (Itanium RTTI) for style;
  `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/msvc_rtti.blood`
- NEW `packages/engine/msvc_rtti_tests.blood`
- NEW `docs/workstreams/WS-2.5-msvc-rtti.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct MsvcTypeDescriptor {
    pub addr: u64          // virtual address of descriptor start (vtable ptr slot)
    pub raw_name: str      // e.g. ".?AVFoo@ns@@"
    pub kind: str          // "class" | "struct" | "enum" | "unknown" (from prefix)
    pub name: str          // readable extracted form: "ns::Foo" (strip .?AV/.?AU/.?AW4 and @@;
                           // back-reference/@ disambiguation kept simple; document)
}

/// Scans mapped non-NOBITS sections of `img` for MSVC type descriptors; sorted by addr;
/// deduplicated by (addr/name? document). Empty for non-PE? Scan any image with sections
/// (document decision); caps/candles malformed bytes, never traps.
pub fn find_msvc_type_descriptors(img: Image) -> Vec<MsvcTypeDescriptor>

/// Formats a raw MSVC decorated RTTI name into readable form when it matches the subset
/// `.?A(V|U|W4)<name>@@` (handles simple `ns@Class@@`, templates left raw-ish documented);
/// `.None` for non-matching input.
pub fn format_msvc_rtti_name(raw: str) -> Option<MsvcTypeDescriptor> // or helper returns tuple/string; document exact helper signature if split
```
Keep interface simple and documented: at least `find_msvc_type_descriptors(img)` and a pure
name-format helper (e.g. `msvc_rtti_kind(raw)->str`, `msvc_rtti_readable(raw)->str`; adapt
names to avoid unused/awkward struct return). Rules:
- Scan bounded sections (size cap, section bounds validated; skip executable? scan all
  non-NOBITS mapped sections including .rdata/.data).
- A candidate descriptor requires: header 2 pointer words before the name (at address
  `desc_addr`), name starts `.?AV`/`.?AU`/`.?AW4`, NUL within max string cap (256), length
  >= 6, name mostly printable ASCII; header pointers are anything/plausible (don't require
  vtable mapping; document heuristic). Avoid overlapping false hits inside a name string
  (advance past NUL after accepting; scan next bytes).
- Dedupe by (addr, raw_name) or name/addr sorted; cap descriptors (e.g. 65536).
- `readable`: `. ?AVns@Foo@@` -> `ns::Foo`; single `.?AVFoo@@` -> `Foo`; nested names with
  `@` -> replace `@` between tokens with `::`; strip trailing `@@`/`@Z`? templates/operators
  left ASCII-sanitized/documented; control chars sanitized.
- Tests synthetic PE/section Image bytes with multiple descriptors (class/struct/enum, names
  before/after section boundaries, too-short/incomplete header, no NUL/long string,
  non-printable chars, overlapping candidates, cap); pure readable-name cases; non-image empty;
  assert addr/raw_name/kind/name and no traps.

## Work items
1. Define struct/helpers and pure name formatter/sanitizer.
2. Implement bounded section scanner with alignment/overlap/normalization rules.
3. Tests as above.

## Acceptance tests
`packages/engine/msvc_rtti_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Complete MSVC demangling, RTTI CompleteObjectLocator/BaseClassArray hierarchy, Mach-O RTTI,
MCP/TUI/loader wiring.
