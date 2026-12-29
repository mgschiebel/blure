# WS-3.1 — ptrace debuggee launch/attach runtime (spawn traced child)

## Goal
Add launch and attach helpers to `packages/blure.debug` on top of the existing ptrace
primitives: spawn a child that stops at exec entry (`PTRACE_TRACEME` + exec), attach to an
existing pid, wait for initial stop, detach/kill cleanup, and a minimal run-until-breakpoint
helper using software breakpoints (single-step over breakpoint then reinsert, resume, wait).

## Background / references
- `packages/blure.debug/ptrace.blood` (read fully: `LinuxSys` extern service, `Debuggee`,
  `ptrace_attach`, `ptrace_detach`, `wait_tracee`, `resume`, `single_step`, `get_regs`,
  `set_regs`, `read_memory`, `write_memory`, `set_breakpoint`, `clear_breakpoint`, `Failure`,
  error constructors; inspect exact signatures/visibility), `ptrace_tests.blood`,
  `packages/blure.debug/package.blood` (ffi symbols list; may need adding libc symbols like
  `fork`, `execve`, `waitpid`, `kill`, `_exit` if not already in LinuxSys; editing package.blood
  allowed if needed; report lockfile changes if any).
- `packages/engine/debug_session.blood` (pure session model; optional integration).
- `blood guide ffi`; `docs/BLOOD_NOTES.md` (no `let mut`, bounds, error handling).

## File scope
- `packages/blure.debug/package.blood` (only if new FFI symbols/service needed)
- NEW `packages/blure.debug/launch.blood`
- NEW `packages/blure.debug/launch_tests.blood`
- NEW `docs/workstreams/WS-3.1-debug-launch.md` (this brief)

Must not edit `ptrace.blood`/other existing files unless strictly required for new symbols;
prefer a separate extern service or reuse `LinuxSys` if accessible. Do not edit
engine/MCP/TUI/docs/README/handoff.

## Interfaces (suggested; keep clean)
```blood
/// Spawns `path` with `argv` traced by this process, stopping at exec entry.
@derive(Eq, Show)
pub struct Launched {
    pub pid: i32,
    pub stopped: bool,
    pub signal: i32,
}

pub fn spawn_traced(path: str, argv: Vec<str>) -> Result<Launched, Failure>
pub fn attach_pid(pid: i32) -> Result<Launched, Failure>   // attach + wait for stop
pub fn detach_clean(d: Debuggee) -> Result<bool, Failure>  // detach, clearing breakpoints first
pub fn kill_debuggee(d: Debuggee) -> Result<bool, Failure> // PTRACE_KILL/kill + reap bounded
pub fn wait_stop_or_exit(d: Debuggee, block: bool, max_polls: u64) -> Result<WaitStatus, Failure>
/// Runs until a software breakpoint hits or process exits (bounded steps/time polls):
/// steps over existing breakpoint by single-step + reinserting int3, resumes, waits; returns
/// which breakpoint id/addr hit or exit status; document result struct.
@derive(Eq, Show)
pub struct RunResult {
    pub stopped: bool,        // true = breakpoint stop, false = exited/signaled/unknown
    pub hit_addr: u64,        // breakpoint address (0 when not stopped at bp)
    pub signal: i32,
    pub exit_code: i32,
    pub polls: u64,
}
pub fn run_until_breakpoint(d: Debuggee, max_polls: u64, max_steps: u64) -> Result<RunResult, Failure>
```
If `fork`/`execve` need variadic `execl`-style or raw extern, choose a safe binding (e.g.
`fork() -> i32`, `execv(path, argv)` using `std.ffi.CStr` array, `waitpid`, `_exit`) and test.
Avoid leaving zombie/orphan children on any error path; tests must reap/kill children with
bounded waits/timeouts and not hang. If ptrace is blocked by environment (EPERM), live tests
should still pass gracefully while testing error paths/pure parsing helpers; document clearly
and don't hide real bugs.

## Work items
1. Inspect ptrace.blood/LinuxSys and package ffi declarations; add minimal new libc symbols
   (fork/execv/await etc.) if needed in package.blood or a new extern service in launch.blood.
2. Implement `spawn_traced`: fork -> child: PTRACE_TRACEME then exec path/argv (on failure
   _exit(127)); parent: waitpid for initial stop, return pid/stopped/signal or error with
   cleanup (kill child if exec failed).
3. Implement `attach_pid` reusing ptrace_attach + wait; `detach_clean` (clear breakpoints via
   existing/read memory? use Debuggee.breakpoints vector restoring bytes with poke/clear then
   ptrace_detach), `kill_debuggee` (kill signal SIGKILL via libc kill, waitpid bounded reaping,
   return).
4. Implement `run_until_breakpoint`: handle stopped process at breakpoint: inspect PC, if it
   sits on an int3 breakpoint address, temporarily restore original byte, single-step,
   reinsert int3, track and loop; pause/resume via ptrace CONT; wait with bounded polls (small
   sleep? avoid unbounded blocking: use WNOHANG loop with max_polls cap, maybe tiny sleep via
   nanosleep extern or busy? Prefer waitpid WNOHANG loop with max_polls; document busy/CPU
   caveat or add nanosleep symbol).
5. Tests: pure helpers; live spawn `/bin/true` or a small child that runs a few instructions
   (`/bin/sleep`? avoid long; maybe `/bin/true` exits quickly: spawn traced, get_regs rip
   nonzero, set breakpoint at child rip? At exec stop PC is _start; set breakpoint at current
   rip, continue/run_until_breakpoint should hit same/entry after? Actually PC at entry stop;
   single_step then continue to exit works. Better test spawn `/bin/true`: spawn_traced returns
   stopped; get_regs ok; detach or continue+killed/reaped; attach_pid(self pid?) not valid; test
   invalid pid error; if EPERM accept documented error but assert cleanup. For breakpoint run,
   spawn traced child, get rip, clear any existing, single_step, set breakpoint at new rip?
   Hmm can design: at entry stop, set breakpoint at current rip, then run_until_breakpoint:
   since stopped at bp, step-over logic executes instruction and reinserts, continues until hit
   again only if code loops; for `/bin/true` likely exits -> RunResult stopped=false exit 0.
   Assert exits cleanly; or spawn shell script loop? Keep deterministic.
   Ensure all children reaped and tests bounded.

## Acceptance tests
`packages/blure.debug/launch_tests.blood` with pure + live/error tests.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
AArch64/other arch, GDB remote protocol, multi-thread tracing, backtrace/maps integration,
MCP/TUI debug UI.
