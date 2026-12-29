# WS-2.4 — ELF SysV/GNU hash table parser and symbol lookup

## Goal
Parse ELF `.hash` (SysV) and `.gnu.hash` sections from loaded images and implement hash/lookup
helpers (symbol name → symbol index / value / address) with bounded reads.

## Background / references
- ELF SysV `.hash`: nbucket u32, nchain u32, bucket[nbucket] u32, chain[nchain] u32;
  lookup uses ELF hash function (`h = (h << 4) + c; g = h & 0xf0000000; if g != 0 h ^= g >> 24;
  h &= ~g`).
- GNU `.gnu.hash`: header nbuckets u32, symoffset u32, bloom_size u32, bloom_shift u32,
  bloom[bloom_size] (word width 32/64 from ELF class), buckets[nbuckets] u32,
  chain[] u32; GNU hash function `h=5381; h = h*33 + c`; lookup bloom filter + bucket +
  chain walk with `hash|1` termination and `h & 1` end check; chain index = bucket + offset.
- `packages/engine/elf_notes.blood`/`elf_version.blood` section style, `types.blood`
  (`Image`, `Symbol`, bits/little_endian); `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_hash.blood`
- NEW `packages/engine/elf_hash_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-hash.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
pub fn elf_hash(name: str) -> u32               // SysV hash
pub fn elfish_gnu_hash(name: str) -> u32         // GNU hash

@derive(Eq, Show)
pub struct SysvHashInfo {
    pub nbucket: u32
    pub nchain: u32
    pub buckets: Vec<u32>
    pub chains: Vec<u32>   // may be capped; document truncation
}

@derive(Eq, Show)
pub struct GnuHashInfo {
    pub nbuckets: u32
    pub symoffset: u32
    pub bloom_size: u32
    pub bloom_shift: u32
    pub bloom: Vec<u64>,   // word values normalized to u64
    pub buckets: Vec<u32>,
    pub chains: Vec<u32>,
}

pub fn parse_sysv_hash(section: [u8], le: bool) -> Option<SysvHashInfo>
pub fn parse_gnu_hash(section: [u8], le: bool, bits: u16) -> Option<GnuHashInfo>

/// Walks the hash table to find `name` using `img.symbols[name]`? Keep pure lookup by index:
/// `lookup_sysv_hash(info, name, symbols: [Symbol]) -> Option<u64>` returns symbol index when
/// name matches symbols[idx].name (bounds-checked index); similarly GNU.
pub fn lookup_sysv_hash(info: SysvHashInfo, name: str, symbols: [Symbol]) -> Option<u64>
pub fn lookup_gnu_hash(info: GnuHashInfo, name: str, bits: u16, symbols: [Symbol]) -> Option<u64>

/// Reads section by name from image and parses; None when absent/malformed.
pub fn elf_hash_info(img: Image) -> Option<(SysvHashInfo, Option<GnuHashInfo>)> // or separate helpers; document
```
Keep interfaces clean; if tuple/Result awkward, use separate `sysv_hash(img)` /
`gnu_hash(img)`. All offsets/counts validated against section length, bloom indexing word
width (32-bit -> u64 pair? GNU bloom uses elfclass word size: 64-bit words for ELF64, 32-bit
for ELF32) and shift bits modulo word size guarded; caps on bucket/chain counts with
`shortcut:` comments; malformed returns None/empty, never traps.

## Work items
1. Implement `elf_hash`/`elfish_gnu_hash` with known test vectors (e.g. SysV hash of "printf",
   "exit"; GNU hash of "printf", "main" — verify constants or compute expected via algorithm
   and include known values).
2. Parse SysV header/buckets/chains with bounds/caps; parse GNU header + bloom/buckets/chain
   with bits-aware bloom width/caps.
3. Implement bounded lookups: SysV bucket walk with chain loop cap; GNU bloom check (test word
   for hash across bloom_size with shift, two bits), bucket start, chain walk until `(h|1)`
   termination with bounded loop; map symbol index to symbols list bounds; return `.None` when
   not found/malformed.
4. Image helpers reading `.hash`/`.gnu.hash` sections by name from `img.data`.
5. Tests hand-build hash sections (LE/BE) with a few symbols, assert parsed headers/counts,
   hash functions, found/missing lookup, collision chain/termination, corrupted/truncated
   section, empty/zero buckets, bloom false-positive fallback to chain, ELF32 bloom width,
   symbol index OOB safe; image helper synthetic.

## Acceptance tests
`packages/engine/elf_hash_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into ELF loader/MCP/TUI, versioned symbol lookup, dynamic symbol sorting, hash table
writing.
