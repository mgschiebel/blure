# WS-2.4 — ELF RELR (packed relative relocations) parser

## Goal
Decode ELF RELR relative-relocation tables (`.relr.dyn`/`DT_RELR`) into relative relocation
offsets/addresses, supporting modern ELF images that pack relative relocations in bitmaps.

## Background / references
- RELR format: sequence of 32/64-bit little-endian words (width = ELF class):
  - even word (LSB 0): address (VA or base-relative depending on table; in `.relr.dyn` it's
    address; document `base` handling like entries are addresses added to base? Spec: entries are
    virtual addresses in dynamic table? Actually DT_RELR entries are addresses relative to base
    load address? ELF gABI: RELR entries are addresses (link-time virtual addresses) of
    relative relocations; first word is address, subsequent odd words are bitmaps of 63/31
    following word-sized slots starting at previous address + word size; document `base` param
    additive semantics and tests).
  - odd word (LSB 1): bitmap; bit i (starting 1) marks address = prev_addr + i*word_size
    (depending on convention: spec: starting at next address after last explicit address;
    document exact formula; standard glibc: each set bit (word>>1) at index i sets relocation
    at `base_addr + i*word_size` where base_addr advances after each bitmap; verify against
    known spec and write tests self-consistent; be explicit).
- `packages/engine/elf_notes.blood`/`elf_hash.blood` section style, `reloc_apply.blood`
  existing relative relocation application; `types.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_relr.blood`
- NEW `packages/engine/elf_relr_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-relr.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Decodes RELR words into sorted addresses (explicit addresses + bitmap-expanded addresses).
/// `bits` 32/64 selects word width; `base` is added to every decoded address (use 0 for
/// link-time VAs in a section, image_base for load-base-relative usage if desired); `le`
/// endianness. Malformed/trailing bytes ignored/partial; capped; never traps.
pub fn parse_relr(data: [u8], base: u64, bits: u16, le: bool) -> Vec<u64>

/// Reads `.relr.dyn` section from `img` (ELF32/64) and decodes with base 0 (document);
/// empty for non-ELF/missing/malformed.
pub fn elf_relr_addresses(img: Image) -> Vec<u64>

/// Applies relative relocations at decoded addresses to an image copy: writes `base_addend +
/// image_base?` Hmm: keep simple: `apply_relr(img, addend) -> (Image, u64 applied)` patches the
/// pointer-sized value at each `.relr.dyn` address to `image_base + addend`? Documentation:
/// relative relocs mean `*addr = load_base + addend` where addend is the value already stored
/// in the slot by the linker; simplest helper patches each slot by adding `delta` to existing
/// word (delta = load_bias) with bounds/overflow checks, via patch API; skipped across
/// NOBITS/bounds; return applied count. Empty on non-ELF.
pub fn apply_relr_delta(img: Image, delta: i64) -> (Image, u64)
```
(Implement `parse_relr` + `elf_relr_addresses` + `apply_relr_delta` with clear docs; follow
standard RELR semantics: bitmap bit i corresponds to `entry + i * wordsize` starting i=0 or 1?
Use the actual gABI rule: for odd word, bit 0 is the bitmap tag; bit i (i>=1) marks `addr + (i-1)*wordsize`? Verify standard:
Algorithm (glibc/lld): `where` tracks next address; on even word: `addr = word; where = addr + wordsize; emit addr`; on odd word: bitmap = word >> 1; for i=0..(wordbits-2): if bitmap & (1<<i): emit where + i*wordsize; where += (wordbits-1)*wordsize. Implement this exact well-known algorithm and document.)
Caps: max entries (e.g. 1,000,000), overflow-safe address math (skip overflow), bits validation
(32/64 else empty), base add overflow skip; endianness support LE/BE; image helper reads
section offset/size bounds and `img.info.bits/little_endian`. Tests: hand-built RELR arrays LE/BE
for 64/32 explicit + bitmaps (multiple bitmaps, zero bitmap, high bits), base addition,
overflow/malformed/trailing bytes, cap; synthetic Image `.relr.dyn`; apply_relr_delta
patches in mapped section, skips NOBITS/OOB, overflow delta handling, original untouched.

## Work items
1. Implement `parse_relr` standard algorithm with caps/overflow safety + endian/bits.
2. Implement section helper and delta application via patch_u32/64 helpers (or patched_copy
   per slot) with stats.
3. Tests as above.

## Acceptance tests
`packages/engine/elf_relr_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Integrating RELR into loader relocations/`reloc_apply`, DT_RELRSZ/DT_RELRENT dynamic parsing,
MCP/TUI wiring.
