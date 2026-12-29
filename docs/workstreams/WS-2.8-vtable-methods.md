# WS-2.8 — Vtable method slot name resolution

## Goal
Resolve C++ vtable method slots to symbol names, extending vtable extraction with readable
method labels: for each recovered `_ZTV<enc>` vtable, map slot target addresses/slots through
image symbols and relocations to symbol names (including mangled/demangled names if simple).

## Background / references
- `packages/engine/classes.blood` (`VtableInfo { class_name, vtable_addr, typeinfo_addr,
  methods: Vec<u64> }`, `extract_vtables`, private `class_name`/slot resolution helpers may be
  reusable same namespace), `packages/engine/demangle.blood` (`demangle`), `types.blood`
  (`Symbol`, `Reloc`), `classes_tests.blood` fixture style.
- `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/vtable_methods.blood`
- NEW `packages/engine/vtable_methods_tests.blood`
- NEW `docs/workstreams/WS-2.8-vtable-methods.md` (this brief)

Must not edit `classes.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct VtableMethod {
    pub class_name: str,
    pub vtable_addr: u64,
    pub slot_index: u64,      // 0-based after 2-word Itanium header (matches classes.blood methods index)
    pub target: u64,          // resolved slot address from extract_vtables
    pub symbol: str,          // matching symbol name (defined symbol at target, or relocation target)
    pub demangled: str,       // demangle(symbol) ?? "" ; empty when not mangled
}

/// For each vtable from `extract_vtables(img)`, resolves method slots to symbol names.
/// Empty for non-ELF/images without vtables; deterministic order same as extract_vtables
/// (class_name then vtable_addr) and slot_index ascending. Bounded/caps; never traps.
pub fn resolve_vtable_methods(img: Image) -> Vec<VtableMethod>

/// Single-slot symbol lookup helper if useful: finds exact-address symbol (defined first,
/// value/addr matching) or relocation at vtable slot address whose symbol matches target.
pub fn vtable_slot_symbol(img: Image, vtable_addr: u64, slot_index: u64, target: u64) -> str
```
Slot address computation: vtable header offsets; slot address = vtable_addr + 16 + slot_index
* pointer_size (8 ELF64, 4 ELF32 if supported; match classes.blood's VT_HEADER/pointer
handling). Relocation lookup: `img.relocs` entry at slot address (or target?) with symbol
name; if no reloc exact, find defined symbol whose `addr == target` (first/lowest name
deterministic; ignore imports addr 0); for ELF32 pointer slot width 4 maybe classes handles
only 8? inspect and document scope. If `symbol` empty, demangled empty; still emit entry.
Caps: methods already capped by classes.blood; cap symbols resolution scan? use linear scan
acceptable (< symbols count) but document complexity; handle duplicate vtable symbols/slots
dedup? preserve classes.blood output order/slots.

## Work items
1. Call `extract_vtables(img)`; for each method slot compute slot address and find symbol:
   exact slot reloc symbol first, else defined symbol at target address; fallback empty.
2. Optionally demangle matching `_Z` symbol via `demangle(symbol)`; empty on None; keep raw
   symbol too.
3. Implement `vtable_slot_symbol` helper per above; document slot arithmetic and ELF32
   behavior (if classes.blood only supports 8-byte slots for ELF32? inspect; handle accordingly).
4. Tests build synthetic ELF `Image` with `_ZTV` symbol, header+method slots, symbols at
   targets (defined, duplicate names), relocation-filled slot symbol, unmapped target, non-ELF
   empty; assert class_name/vtable_addr/slot_index/target/symbol/demangled; malformed/truncated
   images no traps.

## Acceptance tests
`packages/engine/vtable_methods_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Inheritance/overridden method resolution, Mach-O/PE vtables, RTTI base lookups (separate
rtti.blood), MCP/TUI wiring.
