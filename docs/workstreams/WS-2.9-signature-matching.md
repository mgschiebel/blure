# WS-2.9 — Signature matching (FLIRT-style patterns)

## Goal
Provide pure-Blood byte-signature parsing and matching with exact bytes, full wildcards and
nibble masks, plus buffer and mapped-image search with bounded results.

## File scope
- `packages/engine/sign.blood` (new)
- `packages/engine/sign_tests.blood` (new)
- MCP `search_signature` tool integration (`tools_extra.blood`, catalog, tests)
- `docs/workstreams/WS-2.9-signature-matching.md`
- `docs/WORKSTREAMS.md`, `handoff.md`

## Work items
1. `SigByte { value, mask }`; `parse_signature(text)` parses whitespace/comma-separated tokens:
   two hex digits, `??`, `?h`, `h?`; rejects malformed/empty tokens and patterns >4096 bytes.
2. `signature_matches_at(bytes, at, sig)` bounds-safe masked comparison; `search_signature`
   scans buffers allowing overlaps with a result limit.
3. `search_image_signature(img, sig, limit)` scans mapped non-NOBITS sections with bounds
   checks, translating offsets to virtual addresses.
4. Tests cover exact/wildcard/nibble masks, malformed parsing, overlapping/limit search,
   truncation/bounds, and synthetic image sections with NOBITS skipping.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries and run both PTY scripts.

## Out of scope
Full FLIRT `.sig`/`.pat` binary format parsing, CRC16/tail checks, function-boundary anchored
matches, TUI integration, signature generation from reference binaries.
