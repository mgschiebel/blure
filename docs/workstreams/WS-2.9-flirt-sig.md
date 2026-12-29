# WS-2.9 — FLIRT binary `.sig` parser + CRC16 foundation

## Goal
Add a bounded parser for IDA FLIRT binary `.sig` files plus the FLIRT CRC16 helper, so binary
signature libraries can be consumed alongside the existing `.pat` parser.

## Background / references
- `packages/engine/flirt.blood` (`FlirtPattern { name, pattern: Vec<SigByte>, tail, crc16 }`,
  `parse_pat`, `search_flirt_image`, `MAX_FLIRT_*` caps; `SigByte` in `sign.blood`), and
  `packages/engine/sign.blood` (`SigByte { value, mask }`).
- IDA FLAIR `.sig` format (reverse-engineered publicly): header (`IDASGN` magic, version,
  arch/endian/file type/flags, pattern/tree sizes, node counts, CRC16 etc.) followed by tree
  nodes/patterns and optional names; versions vary (v5/v6/v7/v8/v9/v10). Implement a documented
  supported subset, validate bounds/caps aggressively, and return partial/empty rather than
  trapping on malformed/foreign headers. If exact tree layout cannot be fully validated, parse
  header fields and pattern records robustly and clearly document what is supported vs skipped.
- `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/flirt_sig.blood`
- NEW `packages/engine/flirt_sig_tests.blood`
- NEW `docs/workstreams/WS-2.9-flirt-sig.md` (this brief)

Must not edit `flirt.blood`/`sign.blood`/other existing engine files, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct FlirtSig {
    pub name: str
    pub pattern: Vec<SigByte>
    pub tail: Option<Vec<SigByte>>
    pub crc16: Option<u16>
    pub flags: u32
    pub public: bool
}

/// Computes the FLIRT CRC16 over `bytes`. Document exact polynomial/init/final XOR in
/// the header comment and include a known self-check vector in tests.
pub fn flirt_crc16(bytes: [u8]) -> u16

/// Returns true when `crc16` matches the FLIRT CRC16 of `bytes` (helper for verify workflows).
pub fn flirt_crc16_ok(bytes: [u8], crc16: u16) -> bool

/// Parses binary `.sig` bytes into patterns. Header/triple-version subset documented;
/// malformed/truncated/unsupported input returns what was decoded or empty, never traps.
pub fn parse_flirt_sig(data: [u8]) -> Vec<FlirtSig>

/// Parses a `.sig` file from disk via std.sys.Fs (bounded max file size e.g. 64 MiB);
/// missing/unreadable file returns empty.
pub fn load_flirt_sig(path: str) -> Vec<FlirtSig> needs { std.sys.Fs }
```
Caps: max patterns (`MAX_FLIRT_SIG_PATTERNS` e.g. 65536), max name length, max pattern bytes
(1024), max nodes traversed, recursion/iteration guard (no unbounded recursion on hostile
trees); validate all offsets/sizes against `data.len()`, no integer overflow.

## Work items
1. Implement `flirt_crc16` (bounded O(n), document parameters) and test known vectors
   (empty string, `"123456789"`, a few ASCII/byte sequences compute expected constant; if
   uncertain derive from documented algorithm and include the constant).
2. Parse `.sig` header minimally: validate magic (`IDASGN`) if present; extract version and
   available sizes/counts with bounds checks; reject oversized/truncated headers cleanly.
3. Parse pattern/name records/tree within supported subset into `FlirtSig` (set name/pattern/
   tail/crc16/flags/public where format provides); fill unavailable fields with documented
   defaults. Never read out of bounds; stop on malformed records.
4. Add `load_flirt_sig` file helper with max size cap and error swallowing (empty result).
5. Tests: `flirt_crc16` vectors; synthetic minimal `.sig` header + pattern records (or header
   only + malformed/truncated variants), non-`.sig` bytes, huge counts/offsets, cycles/deep
   tree if supported; file helper missing file; assert no traps and bounded outputs.

## Acceptance tests
`packages/engine/flirt_sig_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Writing `.sig` files, exhaustive every-version tree decoding, `.pat` changes, MCP/TUI wiring,
pattern matching integration (`search_flirt_image` already exists).
