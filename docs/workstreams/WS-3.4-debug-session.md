# WS-3.4 — Debugger session model foundation (pure engine)

## Goal
Add a pure, bounded debugger session state model — breakpoints, watchpoints, threads,
registers, memory snapshot and step/continue bookkeeping — as an engine module ready for the
future Linux ptrace backend, MCP debug tools and TUI debug panes.

## Background / references
- Wave 3 plans (`docs/WORKSTREAMS.md`): WS-3.1 Linux ptrace backend, WS-3.3 TUI debug panes,
  WS-3.4 MCP debug tools + debugger session model.
- `packages/engine/types.blood`, `packages/engine/annotations.blood` (caps/validation style),
  `packages/engine/ctypes.blood`; `docs/DECISIONS.md` (untrusted input, native Blood only).
- No FFI/OS calls in this workstream: pure data model/state transitions, unit-testable.

## File scope
- NEW `packages/engine/debug_session.blood`
- NEW `packages/engine/debug_session_tests.blood`
- NEW `docs/workstreams/WS-3.4-debug-session.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum BreakpointKind { Software, Hardware, Read, Write, Access }

@derive(Eq, Show)
pub struct Breakpoint {
    pub id: u32
    pub addr: u64
    pub size: u64          // 1 for code breakpoints; watch size in bytes
    pub kind: BreakpointKind
    pub enabled: bool
    pub temporary: bool    // one-shot breakpoint
    pub condition: str     // optional expression text (stored only)
}

@derive(Copy, Eq, Show)
pub struct ThreadState {
    pub tid: u32
    pub pc: u64
    pub stopped: bool
    pub stop_reason: str   // e.g. "breakpoint", "step", "signal", "exit", "" 
}

@derive(Eq, Show)
pub struct DebugSession {
    pub pid: u32
    pub attached: bool
    pub threads: Vec<ThreadState>
    pub selected_thread: u32
    pub breakpoints: Vec<Breakpoint>
    pub registers: Vec<(str, u64)>
    pub memory: Vec<(u64, u8)>
    pub next_breakpoint_id: u32
}
pub const MAX_DEBUG_BREAKPOINTS: u64 = 4096
pub const MAX_DEBUG_THREADS: u64 = 4096
pub const MAX_DEBUG_MEMORY: u64 = 1048576
pub const MAX_DEBUG_CONDITION: u64 = 1024

pub fn DebugSession.new(pid: u32) -> DebugSession
pub fn add_breakpoint(mut s: DebugSession, addr: u64, size: u64, kind: BreakpointKind, temporary: bool, condition: str) -> Result<u32, str> // returns assigned id
pub fn remove_breakpoint(mut s: DebugSession, id: u32) -> bool
pub fn enable_breakpoint(mut s: DebugSession, id: u32, enabled: bool) -> bool
pub fn breakpoint_by_addr(s: DebugSession, addr: u64) -> Option<Breakpoint> // enabled first exact match; document watch overlap? exact addr only
pub fn consume_temporary_breakpoint(mut s: DebugSession, id: u32) -> bool // removes if temporary
pub fn add_thread(mut s: DebugSession, tid: u32, pc: u64) -> Result<u64, str> // count; duplicate tid rejected or updated? document
pub fn remove_thread(mut s: DebugSession, tid: u32) -> bool
pub fn select_thread(mut s: DebugSession, tid: u32) -> bool
pub fn set_register(mut s: DebugSession, name: str, value: u64) -> Result<u64, str>
pub fn register_value(s: DebugSession, name: str) -> Option<u64>
pub fn write_memory(mut s: DebugSession, addr: u64, bytes: [u8]) -> Result<u64, str> // caps/overflow; stores bytes
pub fn read_memory(s: DebugSession, addr: u64, len: u64) -> Vec<u8> // missing bytes zero? document (recommend 0)
pub fn on_stop(mut s: DebugSession, tid: u32, pc: u64, reason: str) -> u64 // updates thread state/pc, consumes temp bp? returns remaining temp count? document
```
Caps/validation: reject empty/whitespace condition > MAX_DEBUG_CONDITION; size 0/nonzero bounds for watchpoints (code kind size 1 allowed or normalize to 1? document and test); addresses/overflow guarded for watch ranges; duplicate ids never; max breakpoints/threads/memory cells caps reject without partial mutation; `set_register` name non-empty/<=64; memory write bounds and cap. Session starts detached with no threads; methods pure (no FFI/host services).

## Work items
1. Define structs/enums/caps/constructor; implement breakpoint add/remove/enable/lookup/temp
   consume with deterministic ordering (e.g. sorted by id/addr outputs? keep insertion but
   lookup deterministic; document).
2. Implement thread add/remove/select/on_stop/register/memory helpers with validation and
   caps; ensure rejected ops leave state unchanged.
3. Tests: new session defaults; add/remove/enable breakpoints kinds/temp/condition validation
   and cap; breakpoint_by_addr exact/enabled preference/disabled handling; temporary consume
   on_stop behavior; threads add/dup/remove/select/on_stop updates; registers set/read/missing/
   invalid; memory write/read/partial gaps/zero defaults/cap/overflow; malformed long names/
   conditions; assert no traps.

## Acceptance tests
`packages/engine/debug_session_tests.blood` covering item 3.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Real ptrace/OS syscalls, event loop, DWARF condition evaluation, MCP/TUI wiring, protocol DTOs,
persistence.
