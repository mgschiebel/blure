# WS-2.9 — IDA FLIRT `.pat` signature parser/matcher foundation

## Goal
Parse the practical text subset of IDA FLIRT `.pat` signature files and match the parsed
patterns against byte buffers and mapped image sections, reusing `engine.SigByte` and the
`sign.blood` mask helpers. This is the FLIRT entry point that a later slice can extend to
`.sig`/`.pat` binaries, CRC verification and TUI/MCP wiring.

## File scope
- `packages/engine/flirt.blood` (new)
- `packages/engine/flirt_tests.blood` (new)
- `docs/workstreams/WS-2.9-flirt-pat.md` (new)
- Does NOT touch `packages/engine/sign.blood` or any shared/frozen file.

## Interfaces
Consumed: `engine.SigByte { value, mask }`, `engine.signature_matches_at(bytes, at, sig)`,
`engine.Image` (`sections`, `data`).

Exposed (namespace `engine`):

```blood
pub const MAX_FLIRT_PATTERN: u64 = 1024   // bytes per pattern / per tail
pub const MAX_FLIRT_LINE: u64 = 4096      // chars per `.pat` line
pub const MAX_FLIRT_PATTERNS: u64 = 8192  // patterns kept by parse_pat
pub const MAX_FLIRT_NAME: u64 = 256       // bytes per name
pub const MAX_FLIRT_FIELDS: u64 = 64      // fields scanned before the name
pub const MAX_FLIRT_MATCHES: u64 = 4096   // matches per search

pub struct FlirtPattern {
    pub name: str
    pub pattern: Vec<SigByte>
    pub tail: Option<Vec<SigByte>>
    pub crc16: Option<u16>
}

pub struct FlirtMatch { pub offset: u64, pub name: str }

pub fn parse_pat(text: str) -> Vec<FlirtPattern>
pub fn flirt_matches_at(bytes: [u8], at: u64, p: FlirtPattern) -> bool
pub fn search_flirt(bytes: [u8], pats: [FlirtPattern], limit: u64) -> Vec<FlirtMatch>
pub fn search_flirt_image(img: Image, pats: [FlirtPattern], limit: u64) -> Vec<FlirtMatch>
```

## Line grammar (implemented subset)
Whitespace/comma separated fields; the line is `pattern [tail...] [crc] [attributes...] name`:

1. Leading blanks are trimmed. Lines starting with `;`, `#`, `//`, `---` and any line whose
   first field is not a byte pattern (copyright/header text) are skipped.
2. **pattern**: the first field, decoded as bytes:
   - compact hex (`5589E5`) or a single 2-char byte (`48`);
   - `??`, `..`, `*?`, `?*`, `*` and a lone `?`/`.`/`*` are full wildcard bytes;
   - `?h` / `h?` / `.h` / `h.` are nibble masks (low/high nibble fixed, other nibble ignored).
   Odd-length hex fields (`8B?`) are malformed and skip the line.
3. **tail**: following fields that decode as bytes are appended to `tail` (same token rules,
   own `MAX_FLIRT_PATTERN` budget). The tail must immediately follow the pattern when matching.
4. **crc16**: a 4-hex-digit field, `:ABCD` or `ABCD`. `:ABCD` is always the CRC; a bare `ABCD`
   is the CRC only after at least one tail byte, otherwise it is decoded as pattern bytes.
   Numeric attributes after the CRC and `@...` markers (when not the last field) are ignored.
   The CRC is stored, not verified.
5. **name**: the rest of the line from the first field that is neither pattern bytes nor a
   recognized numeric/`@` attribute, trimmed. Empty names or names over `MAX_FLIRT_NAME` skip
   the line.

Constraints: line length ≤ `MAX_FLIRT_LINE` (longer lines are skipped unread), ≤
`MAX_FLIRT_FIELDS` fields (more are skipped), pattern and tail ≤ `MAX_FLIRT_PATTERN` bytes,
at most `MAX_FLIRT_PATTERNS` patterns. Nothing traps on hostile input.

Search semantics: `pattern` then `tail` must match contiguously, overlaps are kept, results are
deduplicated by `(offset, name)` and grouped by pattern order then ascending offset. `limit` is
capped at `MAX_FLIRT_MATCHES`; `limit == 0` returns nothing. `search_flirt_image` scans mapped
non-NOBITS sections with bounds checks and reports virtual addresses; unreadable sections are
skipped.

## Limitations (intentional, for a later slice)
- Text `.pat` only: no binary `.sig`/`.pat` containers, no pattern compression or node tables.
- CRC16 is parsed but never checked, so a non-matching CRC does not reject a hit.
- No reference/relocation resolution (`@`/ref fields), no IDA-specific attributes
  (`public:`/`loc:` prefixes, `+`-refs), no tail-vs-CRC disambiguation beyond the rule above.
- A spaced pattern (`48 89 E5`) parses as one pattern byte plus a tail; matching is identical
  to a compact pattern because both are matched contiguously.
- No anchor/function-boundary checks, no match scoring, no TUI/MCP wiring, no signature
  generation.

## Acceptance tests (`packages/engine/flirt_tests.blood`)
Exact/compact parsing with tail + CRC, spaced wildcard/nibble parsing, CRC with and without
tail, comment/blank/header/malformed skipping, `@` marker handling, duplicate patterns with
deduplicated matches, buffer search limits/overlaps, wildcard/nibble/tail/truncated-buffer
matching, synthetic image sections with NOBITS and out-of-bounds sections skipped, and hostile
long lines/long pattern/long name/too-many-fields caps.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint                  # 0 findings
python3 scripts/check_secrets.py
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui
```

## Out of scope
`.sig` binary format, CRC verification, refs/relocations, MCP `search_signature` changes, TUI
integration, signature generation from reference binaries.
