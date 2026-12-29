# WS-3.1 — Linux /proc debuggee maps and thread-list parser

## Goal
Add Linux `/proc/<pid>/maps` and `/proc/<pid>/task` helpers to the `blure.debug` package:
parse memory map lines into region records (addresses, perms, offset, device, inode, path)
and list thread ids from `/proc/<pid>/task`; bounded, pure string parsers plus host file
helpers for future debugger panes/MCP.

## Background / references
- `packages/blure.debug/package.blood` (currently exists from WS-3.1 ptrace with ffi `LinuxSys`),
  `ptrace.blood` style, `docs/BLOOD_NOTES.md` (no `let mut`, caps, `std.sys.Fs` usage needs
  effect annotations).
- `/proc/pid/maps` format: `start-end perms offset dev inode [path]` hex fields, perms like
  `rwxp`, path may contain spaces and be missing; malformed lines skipped.
- `/proc/pid/task` directory listing: `std.sys.Fs.list`? Inspect `blood show --all std.sys.Fs`
  for directory listing API (`list_dir`/`read_dir`?), or use `std.os.Libc` open/getdents? Prefer
  std.sys.Fs; if directory enumeration unavailable, expose pure `parse_thread_ids(text)` plus
  `list_threads(pid)` reading `/proc/<pid>/task/<tid>/stat`? Check available APIs first and
  design accordingly; document if live directory listing isn't feasible and keep pure parser
  + helper for a supplied list file/path.

## File scope
- NEW `packages/blure.debug/procfs.blood`
- NEW `packages/blure.debug/procfs_tests.blood`
- NEW `docs/workstreams/WS-3.1-procfs.md` (this brief)

Must not edit existing `package.blood`/`ptrace.blood` unless adding a module declaration is
required by Blood package file discovery (inspect; existing files auto-discovered; avoid edits
unless required), engine/MCP/TUI files, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Eq, Show)
pub struct MapRegion {
    pub start: u64,
    pub end: u64,
    pub read: bool,
    pub write: bool,
    pub exec: bool,
    pub shared: bool,      // 's' vs 'p'
    pub offset: u64,
    pub dev: str,
    pub inode: u64,
    pub path: str,
}

@derive(Eq, Show)
pub struct MapList { pub regions: Vec<MapRegion>, pub skipped: u64 }

/// Parses /proc/<pid>/maps text; malformed lines counted in skipped and never trap.
/// Caps regions (e.g. 65536) and path/line lengths; accepts missing path field.
pub fn parse_proc_maps(text: str) -> MapList

/// Parses a newline/whitespace-separated list of positive decimal thread ids; returns
/// sorted unique u32s, skipping invalid/out-of-range tokens; cap count.
pub fn parse_thread_ids(text: str) -> Vec<u32>

/// Reads /proc/<pid>/maps via std.sys.Fs (max cap e.g. 8 MiB) and parses; returns empty
/// MapList on read error/missing pid.
pub fn read_proc_maps(pid: u32) -> MapList needs { std.sys.Fs }

/// Reads thread ids for pid from /proc/<pid>/task (if directory listing unavailable, read
/// /proc/<pid>/task/<tid>/...? design after checking APIs; fallback: try read `/proc/<pid>/stat`
/// and return [pid]; document limitation). Returns sorted unique thread ids, empty on error.
pub fn read_thread_ids(pid: u32) -> Vec<u32> needs { std.sys.Fs }
```
Check `blood show --all std.sys.Fs` / cached fs API for directory reading; if not available,
document fallback. Tests: pure parse tests with valid multi-line maps (exec/read/write/shared,
missing path, spaces in path, malformed lines, overflow start/end, start>end, bad hex, huge
line cap, empty), thread ID parsing duplicates/invalid/cap; host tests under
`provide { std.sys.Host }` reading `/proc/self/maps` non-empty and `read_thread_ids(std.sys.Process.pid())`
contains self pid; missing pid returns empty. No traps and bounded.

## Work items
1. Implement pure map/thread parsers with safe hex parsing (u64), bounds/caps.
2. Implement host read helpers with size caps and error-swallowing; document exact file paths.
3. Tests as above.

## Acceptance tests
`packages/blure.debug/procfs_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Auxv/environ parsing, /proc/<pid>/status, remote debuggers, ptrace modifications, MCP/TUI.
