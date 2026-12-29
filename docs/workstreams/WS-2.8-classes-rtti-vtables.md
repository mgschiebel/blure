# WS-2.8 — C++ class/RTTI/vtable extraction foundation

## Goal
Recover C++ classes from a loaded ELF image the way rizin's class/RTTI analysis does for the
Itanium C++ ABI: find the compiler-generated `_ZTV…` (vtable), `_ZTI…` (typeinfo) and `_ZTS…`
(typeinfo name) symbols, derive a readable class name (`_ZTVN2ns3FooE` → `ns::Foo`), read the
two-word Itanium vtable header (offset-to-top and typeinfo pointer) and the virtual method slots
that follow it, and return one `VtableInfo` per vtable. This is the engine foundation only; MCP
`list_classes`/`list_vtables` and the TUI pane are a later slice.

## Background / references
- Itanium C++ ABI, "Special Names" (`_ZTV`, `_ZTI`, `_ZTS`, `_ZTT`) and the vtable layout:
  offset-to-top, typeinfo pointer, then the virtual function address slots.
- rizin `anal/classes.c` / `rz_bin` C++ demangling and vtables (`bin/cxx`, `rz-bin -cc`), and
  Cutter's class widget, for expected fields (`class name`, `vtable address`, `typeinfo`,
  `methods`).
- Existing engine pieces reused: `Image.symbols` / `Image.sections` / `Image.data` plus
  `Image.section_at`, `Image.read_upto` (address → section bytes) and `engine.demangle`
  (`packages/engine/demangle.blood`).

## File scope
- `packages/engine/classes.blood` (new)
- `packages/engine/classes_tests.blood` (new)
- `docs/workstreams/WS-2.8-classes-rtti-vtables.md` (new)

Not edited: `packages/engine/types.blood` and every other shared engine/MCP/TUI/protocol file,
docs status tables, `README.md`, `handoff.md`. The integrator wires the module into
`anal.blood`/MCP/TUI and updates status docs.

## Interfaces
```blood
namespace engine

@derive(Eq, Show)
pub struct VtableInfo {
    pub class_name: str
    pub vtable_addr: u64
    pub typeinfo_addr: Option<u64>
    pub methods: Vec<u64>
}

pub fn extract_classes(img: Image) -> Vec<VtableInfo>
pub fn extract_vtables(img: Image) -> Vec<VtableInfo>
```

- `extract_vtables` scans defined (`!import`, non-zero address) `_ZTV…` symbols, reads each
  table, sorts by `(class_name, vtable_addr)` and drops duplicates of that pair.
- `extract_classes` is the same list filtered to records with a non-empty class name (what the
  later `list_classes` tool needs).
- Only `.Elf64`/`.Elf32` images are inspected; empty images, non-ELF formats and images without
  vtable symbols return an empty `Vec` (no trapping).
- `typeinfo_addr` is the header's typeinfo slot when it resolves into a mapped section,
  otherwise `.None`.
- `methods` are the slots after the 16-byte header, stopping at the first slot that does not
  resolve to a mapped section.

## Work items
1. Map symbols → candidate vtables (`_ZTV`) and reuse `engine.demangle` for the class name,
   stripping the `vtable for `/`typeinfo for `/`typeinfo name for `/`VTT for ` labels; fall back
   to reading the leading `[N]<len><name>` nested-name components for encodings the demangler
   rejects (e.g. ABI tags: `_ZTVN2ns3FooB5cxx11E` → `ns::Foo`).
2. Identify slots by pointer width (`info.little_endian` honored: 8-byte words in either byte
   order) and bounds-check every read: the table is read with `Image.read_upto`, capped by both
   the enclosing section and the symbol size (max 1024 method slots).
3. Resolve a slot to `raw word → mapped section`, else through `Image.relocs` at that address
   (relative addend for `R_*_RELATIVE`, or the address of the named symbol it is fixed up with).
   Shared objects and PIE executables zero vtable slots in the file and carry the value in a
   relocation, so this is required for real images.
4. Stop method scanning at the first zero/unmapped slot; drop `typeinfo` pointers outside mapped
   sections; skip vtable symbols whose address is unmapped.
5. Sort by class name then vtable address; dedupe `(class_name, vtable_addr)` duplicates
   (duplicate symbols).
6. Malformed input rules: truncated header (< 16 readable bytes) yields no record; a header-only
   table is a valid vtable with no methods; empty/garbage bytes never trap.

## Acceptance tests
`packages/engine/classes_tests.blood` (synthetic x86-64 little-endian images):
- vtable at 0x2000 with typeinfo → 0x2080 and three method slots: class name `ns::Foo`,
  vtable address, typeinfo and method addresses.
- plain `_ZTV5Shape` class name; zeroed slots resolved through a named-symbol relocation
  (typeinfo) and a relative relocation (method).
- stop at the first unmapped method slot; typeinfo pointer outside mapped sections → `.None`.
- truncated header (8 bytes) → no vtable; header-only section → vtable with zero methods;
  unmapped vtable symbol address skipped.
- duplicate symbols dedupe; multiple tables sort by class name then address; nested-name
  fallback when demangling fails; imported `_ZTV`/`_ZTI`/`_ZTS` and non-vtable symbols ignored.
- empty, `.Pe` and symbol-less images → empty `Vec`.
- real `/usr/lib…/libstdc++.so.6` (when present): classes found with non-empty names and
  reloc-resolved method slots.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui
```

## Out of scope
- MCP `list_classes`/`list_vtables` tools, TUI classes pane, project/persistence integration.
- Construction vtables (`_ZTC`), VTTs (`_ZTT`), multiple-inheritance adjustor thunks/`this`
  adjustment beyond the raw offset-to-top word, virtual base tables.
- Mach-O/PE C++ classes, RTTI graph (`__class_type_info` hierarchies, `dynamic_cast` targets).
- DWARF/`.debug_info` class info, DWARF-based method names, demangled method labels per slot.
