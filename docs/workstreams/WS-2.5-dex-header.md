# WS-2.5 — DEX header/checksum verification helper

## Goal
Parse the DexFileHeader fields (magic/version, checksum Adler32, SHA-1 signature, file_size,
header_size, endian_tag, map_off, section sizes/offsets, data sizes) and verify file
integrity (Adler32 checksum and SHA-1 signature) over the DEX bytes, bounded and dependency-free.

## Background / references
- DEX header 0x70 bytes (LE): magic 8 bytes (`dex\n0xx\0`), checksum u32 (Adler32 of bytes from
  offset 12 to file_size), signature 20 bytes (SHA-1 of bytes from offset 32 to file_size),
  file_size u32, header_size u32 (0x70), endian_tag u32 (0x12345678), link_size/off,
  map_off, string_ids_size/off, type_ids_size/off, proto_ids_size/off, field_ids_size/off,
  method_ids_size/off, class_defs_size/off, data_size/off.
- SHA-1 implementation needs pure Blood (no crypto/pkg dependency? check cached std for sha1?
  `blood map std.*`/grep cached packages for sha1; if std has SHA1 use it? else implement
  correct pure SHA-1 in new file with tests against known vectors). Adler32 simple pure loop
  (mod 65521; use u32 wrapping-safe).
- `packages/engine/dex.blood` loader already checks magic/header; this module verifies checksum/
  signature and exposes header fields independently. `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/dex_header.blood`
- NEW `packages/engine/dex_header_tests.blood`
- NEW `docs/workstreams/WS-2.5-dex-header.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct DexHeader {
    pub magic: str,              // e.g. "dex\n035"
    pub version: u32,            // last 3 magic chars parsed as integer? document (e.g. 35/37/38/39/40; 0 if nonnumeric)
    pub checksum: u32,
    pub signature: Vec<u8>,      // 20 bytes
    pub file_size: u32,
    pub header_size: u32,
    pub endian_tag: u32,
    pub link_size: u32,
    pub link_off: u32,
    pub map_off: u32,
    pub string_ids_size: u32,
    pub string_ids_off: u32,
    pub type_ids_size: u32,
    pub type_ids_off: u32,
    pub proto_ids_size: u32,
    pub proto_ids_off: u32,
    pub field_ids_size: u32,
    pub field_ids_off: u32,
    pub method_ids_size: u32,
    pub method_ids_off: u32,
    pub class_defs_size: u32,
    pub class_defs_off: u32,
    pub data_size: u32,
    pub data_off: u32,
}

/// Parses 0x70-byte DEX header; `.None` for short/magiconly invalid header (check magic prefix
/// "dex\n" and 0x70 length; accept version variants; endian tag validation in verify helper).
pub fn parse_dex_header(data: [u8]) -> Option<DexHeader>

/// Pure Adler-32.
pub fn adler32(bytes: [u8]) -> u32

/// Pure SHA-1 returning 20 bytes (implement standard FIPS 180-4; known test vectors).
pub fn sha1(bytes: [u8]) -> [u8; 20] // or Vec<u8> if array init awkward; document

/// Verifies checksum (bytes[12..file_size]) and signature (bytes[32..file_size]) against
/// header + file_size <= data.len(); returns struct flags/status documented.
@derive(Copy, Eq, Show)
pub struct DexVerify {
    pub header_ok: bool,
    pub size_ok: bool,           // file_size <= data.len() and >= 0x70
    pub checksum_ok: bool,
    pub signature_ok: bool,
    pub sha1_matches: bool?      // optional; keep checksum/signature enough
}
pub fn verify_dex(data: [u8]) -> DexVerify
```
SHA-1: need 64-bit operations/wrapping safe (Blood u64 arithmetic wraps? notes say traps on
overflow for u64? Wait handoff says u64 arithmetic traps on overflow; use wrapping helpers for
SHA-1 additions: implement add wrapping via u32/u64 masked operations or checked helper; careful
with rotate shifts/masks; document/test with known vectors: empty "", "abc", "The quick brown
fox jumps over the lazy dog", 56-byte block boundary, >64 bytes multi-block, 1M 'a' maybe not).
Adler32: mod 65521 using u64 accumulation/wrapping safe (avoid overflow with modulo each step or
chunking; u32 max values; use u64? u64 addition could trap on overflow if many bytes? choose
periodic mod (e.g. every 5552 bytes NMAX) or per-byte s1/s2 modulo; document). `verify_dex`
validates header parse, file_size bounds, endian_tag maybe document; checksum range 12..file_size;
signature range 32..file_size; if file_size < ranges -> false; no traps. Caps: header read
fixed 0x70; verify operates over file_size <= data.len() (could be huge; linear O(n) required;
cap maybe 256 MiB? document; if file_size huge use data.len() bound—tests small; no arbitrary
cap needed except memory none; operations linear). Magic string conversion safe (magic bytes
printable/backslash escapes; include NUL stripped? e.g. `"dex\n035"` constructed from first 7
bytes; magic 8th is 0; document exact).

## Work items
1. Implement Adler32/SHA-1 with known test vectors and overflow-safe arithmetic.
2. Parse DEX header fields with exact offsets; verify helper flags/bounds.
3. Tests hand-build minimal DEX header bytes (valid magic/version variants, short 0x6f bytes,
   bad magic, endian tag, sizes) with computed checksum/signature via helper functions (or known
   SHA fixture) then verify true; corrupt checksum/signature/size; SHA/Adler vectors; truncated/
   huge file_size; assert fields/flags and no traps.

## Acceptance tests
`packages/engine/dex_header_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
DEX validation semantics beyond integrity, map list validation, loader changes, MCP/TUI.
