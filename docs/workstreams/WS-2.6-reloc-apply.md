# WS-2.6 — ELF relocation application helper (in-memory patched copy)

## Goal
Apply a bounded subset of ELF REL/RELA relocations to an in-memory `Image` copy (via the
existing patching API) for x86-64/AArch64/ARM common relocation types, returning a new image
and statistics — useful for statically linked/relocated analysis and future loaders.

## Background / references
- `packages/engine/types.blood` (`Reloc { addr, kind, symbol, addend }`, `Image`),
  `packages/engine/patch.blood` (`patch_u32_le`/`patch_u64_le`/`patched_copy`),
  `packages/engine/resolve.blood`/`classes.blood` for relocation quirks.
- Common relocation kinds already decoded by loaders (inspect existing tests/bin loaders for
  exact `Reloc.kind` strings): x86-64 `R_X86_64_RELATIVE` (addend -> 64-bit at addr),
  `R_X86_64_64` (symbol addr + addend), `R_X86_64_GLOB_DAT`/`JUMP_SLOT` (symbol addr),
  `R_X86_64_PC32`/`PLT32` (target - addr + addend), `R_X86_64_32`/`32S` (bounds-checked);
  AArch64 `R_AARCH64_RELATIVE`, `R_AARCH64_ABS64`, `R_AARCH64_GLOB_DAT`/`JUMP_SLOT`,
  `R_AARCH64_PREL32`, `R_AARCH64_CALL26`/`JUMP26` (imm26 instruction patch);
  ARM `R_ARM_RELATIVE`, `R_ARM_ABS32`, `R_ARM_GLOB_DAT`/`JUMP_SLOT`.
  Others skipped (counted in stats; documented).
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/reloc_apply.blood`
- NEW `packages/engine/reloc_apply_tests.blood`
- NEW `docs/workstreams/WS-2.6-reloc-apply.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct RelocStats {
    pub applied: u64,
    pub skipped_unsupported: u64,
    pub skipped_unresolved: u64,
    pub skipped_out_of_bounds: u64,
}

/// Applies relocations to a copy of `img`; original untouched. Symbol targets resolve from
/// `img.symbols` by name (first defined non-import matching symbol; `.None` if missing/zero
/// for absolute types -> skipped_unresolved; PC-relative/GOT-style unresolved -> skip).
/// Relocations processed in `img.relocs` order; sym addend semantics: REL uses current value
/// at target as implicit addend, RELA uses `Reloc.addend` (Reloc has addend field; loaders may
/// set 0 for REL, so for REL read existing word as addend and document).
pub fn apply_relocations(img: Image) -> (Image, RelocStats)

/// Pure single-relocation helper for unit tests: returns patched image + stats.
pub fn apply_one_relocation(img: Image, r: Reloc, stat: RelocStats) -> (Image, RelocStats) // or private + expose via main; document
```
Keep interface minimal: at least `apply_relocations(img) -> (Image, RelocStats)` plus maybe
`apply_relocation_copy` if useful. Bounds: every patch validated by patch API; if patch fails
(bounds/NOBITS/overflow) increment skipped_out_of_bounds and continue with unchanged image
(patch_bytes validates atomically); address arithmetic uses wrapping-safe u64/i64 math and
checks >2^64 fits; no traps on malformed relocs/unknown kinds/symbol names. Instruction
offset branches: validate immediate alignment/range and use bitfield mask preserving opcode
bits; skip if target out of ARM/AArch64 branch range.

## Work items
1. Symbol resolution helper (defined symbol first match, imports ignored for target address;
   document fallback to any symbol? keep defined).
2. Implement x86-64 reloc kinds listed using little-endian patching; 32-bit bounds check
   signed/unsigned; PC-relative relative to relocation place `P = r.addr`.
3. Implement AArch64/ARM kinds: ABS64/ABSOLUTE, GLOB_DAT/JUMP_SLOT, PREL32, CALL26/JUMP26
   bitfield patch with range/alignment checks; relative addend semantics for REL vs RELA.
4. Stats counting and continue-on-error semantics; non-ELF images with relocs? apply based on
   img.info.arch/format; document supported format/arch gating (empty stats/skip all others).
5. Tests synthetic Images with sections + symbols + relocs: each supported kind applied and
   bytes verified, addend/PC relative math, REL implicit addend, unresolved symbol skip,
   out-of-bounds/NOBITS skip, unknown kind skip, original image unmodified, overflow/hostile
   addresses, branch range rejection; assert stats and no traps.

## Acceptance tests
`packages/engine/reloc_apply_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Dynamic loader/GOT/PLT rewriting, TLS relocations, ifunc, COPY relocations, writing patched
image to disk, wiring into loader/MCP/TUI.
