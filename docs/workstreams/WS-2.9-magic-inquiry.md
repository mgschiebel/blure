# WS-2.9 — File magic / inquiry

## Goal
Identify common binary, archive, compressed, image, document and script formats from leading
bytes in pure Blood, safely returning `MagicHit { name, description }` values.

## File scope
- `packages/engine/magic.blood` (new)
- `packages/engine/magic_tests.blood` (new)
- `docs/workstreams/WS-2.9-magic-inquiry.md`

## Work items
1. Public `identify(bytes) -> Vec<MagicHit>` and `detect_format(bytes) -> Option<MagicHit>`;
   short/unknown input returns empty/`.None` without trapping.
2. Recognize ELF (class/endian/type/machine), PE32/PE32+ machine, Mach-O thin/fat (32/64,
   endian, CPU), COFF objects, DEX, WASM, ar, ZIP, gzip, bzip2, xz, zstd, LZ4, 7z, RAR, TAR
   (`ustar` at 257), PDF, PNG, JPEG, GIF, SQLite, Windows PDB, LLVM bitcode and shebang scripts.
3. Fix Mach-O endianness mapping for magic words (`cf fa ed fe` = 64-bit little-endian,
   `fe ed fa cf` = big-endian; same for 32-bit/fat) so CPU and endian descriptions are right.
4. Tests cover synthetic headers for each family, description details, truncated prefixes of
   signatures, short/random noise, and no-trapping behavior.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries and run both PTY scripts.

## Out of scope
Deep format validation beyond signatures, MIME database/extension lookup, MCP/TUI integration,
entropy/compression heuristics, malware classification.
