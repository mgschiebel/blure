# WS-2.8 — Itanium C++ RTTI base-class hierarchy parser

## Goal
Recover Itanium C++ RTTI typeinfo records and base-class relationships from ELF images, so
C++ class hierarchy can be surfaced beyond flat vtables.

## Background / references
- Itanium ABI RTTI objects in ELF: `_ZTV<enc>` vtable (existing `classes.blood`), `_ZTI<enc>`
  typeinfo object, `_ZTS<enc>` typeinfo name string. Classic (pre-C++11/partial) layout:
  `_ZTI` starts with pointer to `__class_type_info`/`__si_class_type_info`/`__vmi_class_type_info`
  vtable (often via relocation), followed by `_ZTS` pointer (relocation) and, for
  `__si_class_type_info`, base `_ZTI` pointer; `__vmi_class_type_info` has flags/base_count
  and base entries `(base_typeinfo ptr, offset_flags)` (32-bit legacy format or 64-bit
  `__base_class_type_info`). Modern libstdc++/libc++ layouts vary; handle the common
  relocation-filled pointer slots and document limitations.
- `packages/engine/classes.blood` (`_ZTV`/`_ZTI`/`_ZTS` symbol naming, `slot_target`
  relocation resolution pattern), `packages/engine/demangle.blood` or `classes.blood`
  `class_name` helper (check visibility), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/rtti.blood`
- NEW `packages/engine/rtti_tests.blood`
- NEW `docs/workstreams/WS-2.8-rtti-hierarchy.md` (this brief)

Must not edit `classes.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct RttiBase {
    pub class_name: str
    pub base_name: str
    pub typeinfo_addr: u64
    pub base_typeinfo_addr: u64
    pub offset: i64         // base subobject offset if parsed, 0 otherwise
    pub public: bool        // false when virtual/private flag indicated; default true
}

@derive(Eq, Show)
pub struct RttiClass {
    pub class_name: str
    pub typeinfo_addr: u64
    pub name_addr: Option<u64>
    pub bases: Vec<RttiBase>
    pub is_virtual_base: bool
}

/// Extracts RTTI classes + direct base links from ELF images (empty for non-ELF/no `_ZTI`).
pub fn extract_rtti(img: Image) -> Vec<RttiClass>

/// Classifies the typeinfo kind from the first pointer/named vtable symbol where possible:
/// "si", "vmi", or "class" (fallback) — documented heuristic.
pub fn rtti_kind(img: Image, typeinfo_addr: u64) -> str
```
Base links may be recovered either from the `__si_class_type_info` base pointer slot or from
the `_ZTI` symbol's base typeinfo pointer when readable through `img.read_upto`/relocations.
Every pointer read is bounds-checked; only target addresses mapping to known `_ZTI` symbols
(or mapped sections) are kept; cycle/malformed reads stop cleanly. Cap classes/bases.

## Work items
1. Scan ELF symbols for `_ZTI` (and `_ZTS` for names); derive readable class names
   (`_ZTI3Foo` -> `Foo` or reuse classes.blood normalization if private helper accessible).
2. Read typeinfo objects with pointer-width awareness (ELF64/32, endian) and relocation
   fallback for zeroed file slots (mirror `classes.blood` `slot_target` approach or write
   bounded local resolver; don't copy excessively).
3. Recover bases: resolve base `_ZTI` pointer slots / class-type-info layout; map base
   typeinfo address back to `_ZTI` symbol class name; include offset/public flags where
   parseable, defaults documented.
4. `rtti_kind` heuristic based on name/symbol/pointer contents; never trap on hostile bytes.
5. Tests build synthetic ELF `Image` with `_ZTI`/`_ZTS` symbols and mapped section bytes +
   relocation entries: single class, derived class (`__si`), multiple bases (`__vmi`),
   zeroed pointer resolved via relocation, malformed/truncated typeinfo, non-ELF image ->
   empty; assert class names/bases addresses/offset/public and no traps.

## Acceptance tests
`packages/engine/rtti_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Full Itanium ABI RTTI runtime, libc++ vs libstdc++ exhaustive variants, virtual-base offset
adjustments, Mach-O/PE C++ metadata, MCP/TUI wiring.
