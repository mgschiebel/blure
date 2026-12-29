# WS-2.15 — Persist annotations in project v3

## Goal
Persist the engine annotations store (comments, flags, bookmarks) in the native JSON project
format as v3, keeping v1/v2 project files loadable, and round-trip them through MCP
`save_project`/`load_project` and TUI console `save`/`load`.

## Background / references
- `packages/engine/annotations.blood` (`Annotations { comments, flags, bookmarks }`,
  `Comment { addr, text }`, `Flag { addr, size, name }`, `Bookmark { addr, label }`).
- `packages/protocol/protocol.blood` (`ProjectFile` v1, `ProjectFileV2`, conversion helpers
  `ProjectTypeOut` etc.; follow exact existing patterns).
- `packages/blure.mcp/project.blood` (save writes v2; load accepts v1/v2; types store in
  `Server.types`/`applied_types`/`annotations`), `packages/blure.mcp/tools_tests.blood`.
- `packages/blure.tui/app.blood` console save/load project commands + `app_tests.blood`.
- `docs/BLOOD_NOTES.md`, `docs/DECISIONS.md`.

## File scope
- `packages/protocol/protocol.blood`
- `packages/blure.mcp/project.blood`
- `packages/blure.mcp/tools_tests.blood`
- `packages/blure.tui/app.blood`
- `packages/blure.tui/app_tests.blood`
- NEW `docs/workstreams/WS-2.15-project-annotations.md` (this brief)

Must not edit engine files, other MCP/TUI files, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken existing tests.

## Interfaces / format
```blood
// protocol DTOs (suggested names)
@derive(std.Json) pub struct ProjectCommentOut { pub addr: u64, pub text: str }
@derive(std.Json) pub struct ProjectFlagOut { pub addr: u64, pub size: u64, pub name: str }
@derive(std.Json) pub struct ProjectBookmarkOut { pub addr: u64, pub label: str }
@derive(std.Json) pub struct ProjectFileV3 {
    pub version: u32            // must be 3
    pub path: str
    pub seek: u64
    pub types: Vec<ProjectTypeOut>
    pub applied_types: Vec<ProjectAppliedTypeOut>
    pub comments: Vec<ProjectCommentOut>
    pub flags: Vec<ProjectFlagOut>
    pub bookmarks: Vec<ProjectBookmarkOut>
}
```
Add conversion helpers engine.Annotations ↔ protocol DTOs using `sorted_comments/flags/
bookmarks` for deterministic output (keep entry order sorted). `save_project` writes v3 with
current session annotations; `load_project`:
- v3: restore path/seek/types/applied_types/annotations (replace state completely; validate
  annotations through engine API or construct directly? Prefer add_comment/set_flag/add_bookmark
  and stop on error -> tool error/invalid project or skip invalid? Document and test; simplest:
  rebuild via engine methods and if any rejects, return "invalid project file" error and leave
  previous state untouched — ensure atomicity by building new Annotations before assigning).
- v2: restore types/applied as today, reset annotations to empty.
- v1: existing behavior resets types/applied/annotations.
TUI `save` writes v3 (TUI has no annotations state yet: write empty comments/flags/bookmarks;
TUI types persisted as before); TUI `load` accepts v3 and restores types/seek/path (ignore
annotations or store? TUI has no annotations field; document ignoring v3 annotations in TUI for
now, or if trivial add? Do not add new UI panes). Update existing project tests for v3 format
where they assert version/fields (existing v1/v2 fallback tests must stay). Add tests:
- MCP: add comment/flag/bookmark via existing MCP tools (or engine), save_project, fresh state
  load_project, verify list_comments/list_flags/list_bookmarks match; v2 legacy file loads with
  empty annotations; malformed annotation v3 (empty text/over-cap/invalid flag size) rejected
  cleanly without corrupting prior state; v3 missing field invalid project file.
- TUI: save writes v3, load restores path/seek/types, v2/v1 fallback still passes.

## Work items
1. Add v3 DTOs + conversion helpers to protocol (keep ProjectFile/ProjectFileV2 untouched).
2. Update MCP save_project to write v3 from server annotations; update load_project fallback
   chain v3 -> v2 -> v1 with atomic state replacement.
3. Update TUI save/load for v3 compatibility (empty annotations written; type restoration kept).
4. Tests per above, preserving all existing project tests.
5. Check `blood check`, `blood lint`, `blood test`, both binary builds.

## Acceptance tests
Expanded `packages/blure.mcp/tools_tests.blood` and `packages/blure.tui/app_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
TUI annotation panes/commands, MCP resource snapshot annotations, project migrations beyond
reading v1/v2, annotation persistence in other files.
