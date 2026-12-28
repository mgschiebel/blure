# WS-2.9 — Binary diff module

## Goal
A pure-Blood binary diff over two byte buffers that a caller can use to compare two loaded
images (or any buffers): common prefix/suffix, a differing-byte count, and coalesced change
hunks with correct offsets, computed with bounded memory and no traps on empty, tiny or huge
inputs.

## Background / references
- rizin `rz_diff_bytes`-style byte diffing and `rz_core_diff` output shape (hunks of
  removed/added bytes at an offset).
- `docs/ARCHITECTURE.md` (engine is a pure library; no UI/MCP types), `docs/BLOOD_NOTES.md`
  (Vec views, `std.slice.to_vec`, cap-and-flag style used by loaders).
- `packages/engine/format.blood` for the module style (`namespace engine`, `pub fn`).

## File scope
- `packages/engine/diff.blood` (new)
- `packages/engine/diff_tests.blood` (new)
- `docs/workstreams/WS-2.9-binary-diff.md` (this brief)

Must not edit `packages/engine/types.blood` or any other engine file, MCP/TUI packages,
`README.md`, `docs/WORKSTREAMS.md` or `handoff.md`; integration (MCP tool, TUI diff pane) is a
later workstream.

## Interfaces
```blood
pub const DIFF_MERGE_GAP: u64 = 8        // equal runs this short merge into one hunk
pub const MAX_DIFF_HUNKS: u64 = 256      // more ranges mark the summary truncated
pub const MAX_DIFF_HUNK_BYTES: u64 = 4096 // per-side byte cap; longer sides are cut

pub struct DiffHunk { pub offset: u64, pub removed: Vec<u8>, pub added: Vec<u8> }
pub struct DiffSummary {
    pub bytes_a: u64, pub bytes_b: u64
    pub common_prefix: u64, pub common_suffix: u64
    pub differing_bytes: u64
    pub hunks: Vec<DiffHunk>
    pub truncated: bool
}
pub fn diff_bytes(a: [u8], b: [u8]) -> DiffSummary
```
Contract: `offset` is the hunk start in A (the insertion point when `removed` is empty);
`removed`/`added` are the aligned middle bytes from A and B, so a hunk always describes one
positional range on both sides. `differing_bytes` counts mismatched aligned positions in the
middle region (missing bytes on the shorter side count as differing) and is exact even when the
hunks are capped. `common_prefix + common_suffix <= min(len_a, len_b)`.

## Work items
1. Trim the common prefix and the common suffix (suffix capped so it never overlaps the prefix).
2. Scan the middle positionally, counting differing positions without allocating.
3. Group differences into ranges: a run of up to `DIFF_MERGE_GAP` equal bytes between two
   differences keeps them in one hunk; a longer run splits.
4. Materialize hunks with offset `prefix + range.from`, clamping each side to its buffer (pure
   insertions/deletions have an empty side) and cutting each side at `MAX_DIFF_HUNK_BYTES`.
5. Bound work and memory: stop collecting after `MAX_DIFF_HUNKS` ranges and set `truncated`
   when the hunk count or a hunk side was capped.
6. Empty inputs, equal inputs, fully different inputs, unequal lengths and zero bytes on one
   side of an alignment must all produce correct counts and never trap.

## Acceptance tests
`packages/engine/diff_tests.blood`:
- identical buffers: full prefix, no hunks, zero differing bytes; both empty.
- completely different equal-length buffers: one hunk at offset 0, exact removed/added bytes.
- insertion and deletion at start, middle and end: offsets, empty sides, differing counts.
- unequal middle lengths (`abcXXdef` vs `abcYYYYdef`): counts and hunk content.
- empty vs nonempty in both directions.
- a trailing zero byte against a missing byte counts as differing (no zero-filler bug).
- coalescing across a 4-byte equal run (one hunk) and splitting across a 16-byte run (two
  hunks with offsets 4 and 21).
- caps: 5000 different bytes are cut to `MAX_DIFF_HUNK_BYTES` and flagged; 300 separated
  differences stop at `MAX_DIFF_HUNKS` and are flagged.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
```

## Out of scope
Semantic/structural binary diff (function matching, signature hashes), Myers/LCS minimal edit
scripts, hexdump-style rendering, MCP `diff_bytes` tool, TUI diff pane, patch application, and
diffing `Image` objects by section/address (callers pass buffers).
