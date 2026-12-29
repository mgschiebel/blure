# WS-2.15 — Annotations model (comments/flags/bookmarks)

## Goal
Add a pure, bounded engine model for user annotations — comments, flags and bookmarks keyed by
virtual address — with add/update/remove/list/rename operations and address lookup, ready for
later project persistence and TUI/MCP integration.

## Background / references
- `docs/ARCHITECTURE.md` planned model additions include `IoMap`, `Flag`, `TypeDef`,
  `ClassDef`; `docs/DECISIONS.md` says projects use our native JSON/TOML format (no rizin
  compatibility).
- `packages/engine/types.blood` for existing type/model conventions (`Symbol`, `Section`).
- `packages/engine/callgraph.blood` / `ctypes.blood` for pure module/test style.
- `docs/BLOOD_NOTES.md` (no `let mut`, `@derive`, bounds checks, caps).

## File scope
- NEW `packages/engine/annotations.blood`
- NEW `packages/engine/annotations_tests.blood`
- NEW `docs/workstreams/WS-2.15-annotations.md` (this brief)

Must not edit existing engine files, protocol DTOs, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`. Persistence/protocol wiring is
left to the integrator.

## Interfaces
```blood
/// A user comment at an address (text trimmed, capped, non-empty).
@derive(Eq, Show)
pub struct Comment {
    pub addr: u64
    pub text: str
}

/// A named flag/label covering [addr, addr + size) (size defaults to 1; nonzero).
@derive(Eq, Show)
pub struct Flag {
    pub addr: u64
    pub size: u64
    pub name: str
}

@derive(Eq, Show)
pub struct Bookmark {
    pub addr: u64
    pub label: str
}

/// Ordered, deduplicated annotation store for one image/session.
pub struct Annotations {
    pub comments: Vec<Comment>
    pub flags: Vec<Flag>
    pub bookmarks: Vec<Bookmark>
}

pub const MAX_ANNOTATION_TEXT: u64 = 4096
pub const MAX_FLAG_NAME: u64 = 256
pub const MAX_ANNOTATIONS: u64 = 65536

pub fn Annotations.new() -> Annotations
pub fn add_comment(mut a: Annotations, addr: u64, text: str) -> Result<u64, str>
// replaces existing comment at addr (if any); trims whitespace; returns count or error message
pub fn remove_comment(mut a: Annotations, addr: u64) -> bool
pub fn comment_at(a: Annotations, addr: u64) -> Option<str>

pub fn set_flag(mut a: Annotations, addr: u64, size: u64, name: str) -> Result<u64, str>
// flags names unique across store; replacing same (addr,size,name) is idempotent; returns count
pub fn remove_flag(mut a: Annotations, name: str) -> bool
pub fn flags_at(a: Annotations, addr: u64) -> Vec<Flag>  // covering addr <= addr < addr+size
pub fn flag_by_name(a: Annotations, name: str) -> Option<Flag>

pub fn add_bookmark(mut a: Annotations, addr: u64, label: str) -> Result<u64, str>
pub fn remove_bookmark(mut a: Annotations, addr: u64) -> bool
pub fn bookmark_at(a: Annotations, addr: u64) -> Option<str>

/// Sorted merge-friendly snapshot helper; comments by addr asc, flags by (addr, name),
/// bookmarks by addr asc.
pub fn sorted_comments(a: Annotations) -> Vec<Comment>
pub fn sorted_flags(a: Annotations) -> Vec<Flag>
pub fn sorted_bookmarks(a: Annotations) -> Vec<Bookmark>
```
Exact result semantics (return value = total entries in that collection after operation, or
clear `str` error message on cap/invalid input) must be documented in the module header and
tested. Empty/whitespace-only text/name is rejected; over-cap adds/updates rejected without
mutating partial state; duplicate comment/bookmark at same address replaces text/label.

## Work items
1. Implement the structs, caps and constructors with no FFI/host services.
2. Implement add/remove/lookup/update for comments, flags and bookmarks with deterministic
   ordering and dedup rules; bounds/overflow-safe flag range checks (`addr + size` overflow is
   rejected).
3. Provide sorted snapshot helpers (stable ordering, no duplicate addresses).
4. Ensure rejected operations leave the store unchanged (validate before mutation).
5. Tests cover: add/replace/remove comments, trim/caps/empty rejection, overflow flag range,
   duplicate flag name replacement, covering lookup at start/inside/past end, bookmark
   add/replace/remove, sorted order, cap behavior and malformed input never trapping.

## Acceptance tests
`packages/engine/annotations_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Protocol/JSON serialization (integrator), MCP tools, TUI rendering/commands, persistence into
project files, undo/redo or notes at ranges.
