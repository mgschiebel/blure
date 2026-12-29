# WS-2.5 — Archive parser foundation (ar + ZIP metadata)

## Goal
Parse common archive containers — Unix `ar` archives and ZIP files — into a bounded entry
metadata model (names, offsets, sizes, compression method/CRC) without decompression, so
archives can be recognized/surfaced later as formats.

## Background / references
- Unix `ar` format: global `!<arch>\n` magic, 60-byte member headers (name 16, mtime 12, uid 6,
  gid 6, mode 8, size 10, fmag `` `\n ``), GNU/BSD extended names (`//` string table, `/offset`,
  `#1/<len>` BSD inline names), alignment padding to even offsets, `/` and `//` special members.
- ZIP format: End of Central Directory (EOCD `PK\x05\x06`, scan bounded tail), Central
  Directory entries (`PK\x01\x02`) with method, CRC32, compressed/uncompressed sizes, name
  length/offset, local header offset; ZIP64 extra field (0x0001) can be rejected/`.None` with
  documented limitation.
- `packages/engine/magic.blood` for archive magic detection patterns; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/archive.blood`
- NEW `packages/engine/archive_tests.blood`
- NEW `docs/workstreams/WS-2.5-archives.md` (this brief)

Must not edit `magic.blood`, other existing engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct ArchiveEntry {
    pub name: str
    pub offset: u64       // file offset of member data (ar) or local header (zip)
    pub size: u64         // uncompressed/payload size
    pub compressed_size: u64  // equal to size for ar; deflated size for zip
    pub method: u16       // 0 = stored for ar; zip method (8 deflate etc.)
    pub crc32: u32        // ar synthetic 0; zip CRC32
}

/// Parses an `ar` archive from raw bytes; returns `.None` when magic/header invalid.
/// Malformed/truncated archives return entries parsed so far or empty without trapping.
pub fn parse_ar(bytes: [u8]) -> Option<Vec<ArchiveEntry>>

/// Parses ZIP central-directory entries from raw bytes; returns `.None` when no valid EOCD.
pub fn parse_zip(bytes: [u8]) -> Option<Vec<ArchiveEntry>>

/// Dispatches by magic; `.None` for non-archives.
pub fn parse_archive(bytes: [u8]) -> Option<Vec<ArchiveEntry>>
```
Set explicit caps (`shortcut:` comments): max entries (e.g. 4096), max name length (e.g. 1024),
max central-directory/EOCD search tail; reject overflowing offsets/sizes; never trap.

## Work items
1. `parse_ar`: validate `!<arch>\n`, iterate 60-byte headers with bounded size/offset checks,
   honor even padding, skip special `/` symbol table and `//` name table while resolving GNU
   `/offset` names and BSD `#1/<len>` names; return entries with data offset/size, method 0,
   compressed_size == size, crc32 0. Reject bad fmag/truncated member gracefully.
2. `parse_zip`: find EOCD in bounded tail (min(65535, len) bytes), read total entries,
   central-directory size/offset, validate within file; iterate central directory entries
   with fixed 46-byte header + name/extra/comment lengths, bounds-check every field; parse
   method/CRC/compressed/uncompressed sizes/local header offset; skip ZIP64 sentinel entries
   or report documented limitation; malformed/truncated stops with partial entries.
3. `parse_archive`: check `ar` magic then ZIP magics (`PK\x03\x04` or EOCD present); otherwise
   `.None`.
4. Tests hand-build minimal `ar` bytes (two regular members, odd-size padding, GNU `//` long
   name table, BSD `#1/` name, truncated/bad fmag) and minimal ZIP bytes (stored + deflated
   entries with central directory/EOCD, malformed offsets, truncated EOCD, non-archive bytes);
   assert names/offsets/sizes/method/CRC and no traps.

## Acceptance tests
`packages/engine/archive_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Extracting/decompressing members, wiring archive loading into `Image`/`engine.load`, ZIP64,
ZIP encryption, tar formats, MCP/TUI.
