# WS-3.1 — Linux x86-64 ptrace debugger backend foundation

## Goal
Create a new pure-Blood debug backend package (`packages/blure.debug`) implementing Linux
x86-64 ptrace primitives behind a small extern service: attach/detach, wait, continue,
single-step, register read/write, memory read/write, and software breakpoints (int3 patch/
restore); with safe error handling and tests that do not hang or leak child processes.

## Background / references
- `docs/WORKSTREAMS.md` WS-3.1 (Linux x86-64 ptrace backend: attach/launch, breakpoints, step,
  continue, regs, memory, maps, threads, backtrace) — this is the foundation slice: attach/
  detach/wait/cont/step, regs, memory, breakpoints.
- `packages/engine/debug_session.blood` (pure session model), `docs/BLOOD_NOTES.md`,
  `docs/DECISIONS.md`, `blood guide ffi` (extern service + `ffi: Ffi { symbols: [...] }`).
- Linux ptrace constants (x86-64): PTRACE_TRACEME=0, PEEKTEXT=1, PEEKDATA=2, POKETEXT=4,
  POKEDATA=5, CONT=7, KILL=8, SINGLESTEP=9, GETREGS=12, SETREGS=13, ATTACH=16, DETACH=17,
  SETOPTIONS=0x4200; `struct user_regs_struct` field order/width (27 u64 fields: r15,r14,r13,
  r12,rbp,rbx,r11,r10,r9,r8,rax,rcx,rdx,rsi,rdi,orig_rax,rip,cs,eflags,rsp,ss,fs_base,gs_base,
  ds,es,fs,gs); int3 = 0xcc; waitpid status macros WIFSTOPPED/WSTOPSIG/WIFEXITED.
- `std.sys.Process.pid`/signal helpers; for spawning a child in tests you may declare minimal
  extern service functions (`fork`, `waitpid`, `ptrace`, `_exit`, `execv`/`execve`) in the new
  package with `ffi: Ffi { symbols: [...] }`; avoid C FFI to upstream cutter/rizin libraries.

## File scope
- NEW `packages/blure.debug/package.blood` (Package manifest with `ffi: Ffi { symbols: [...] }`,
  deps `[Dep { name: "engine" }]`)
- NEW `packages/blure.debug/ptrace.blood`
- NEW `packages/blure.debug/ptrace_tests.blood`
- NEW `docs/workstreams/WS-3.1-ptrace-backend.md` (this brief)

Must not edit workspace.blood (members already `packages/*`), package.lock unless truly required
(run `blood pkg lock` only if check demands, sequentially, and report), engine/MCP/TUI files,
`README.md`, `docs/WORKSTREAMS.md`, `docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces (suggested; keep clear and documented)
```blood
@derive(Copy, Eq, Show)
pub enum DebugError { Attach, Detach, Wait, Cont, Step, GetRegs, SetRegs, Peek, Poke }
@derive(Show) pub struct DebugFailure { pub kind: DebugError, pub errno: i32, pub message: str }

@derive(Copy, Eq, Show)
pub struct Regs {
    pub r15: u64, pub r14: u64, pub r13: u64, pub r12: u64,
    pub rbp: u64, pub rbx: u64, pub r11: u64, pub r10: u64,
    pub r9: u64, pub r8: u64, pub rax: u64, pub rcx: u64,
    pub rdx: u64, pub rsi: u64, pub rdi: u64, pub orig_rax: u64,
    pub rip: u64, pub cs: u64, pub eflags: u64, pub rsp: u64,
    pub ss: u64, pub fs_base: u64, pub gs_base: u64,
    pub ds: u64, pub es: u64, pub fs: u64, pub gs: u64,
}
@derive(Copy, Eq, Show)
pub struct WaitStatus { pub pid: i32, pub stopped: bool, pub exited: bool, pub signal: i32, pub exit_code: i32 }

pub struct Debuggee { pub pid: i32, pub breakpoints: Vec<(u64, u8)> } // saved original byte at addr

pub fn ptrace_attach(pid: i32) -> Result<Debuggee, DebugFailure>
pub fn ptrace_detach(mut d: Debuggee) -> Result<bool, DebugFailure>  // restores breakpoints? document; detach leaves tracee
pub fn wait_tracee(d: Debuggee, block: bool) -> Result<WaitStatus, DebugFailure> // waitpid(pid, &status, WNOHANG if !block)
pub fn resume(d: Debuggee, sig: i32) -> Result<bool, DebugFailure>   // PTRACE_CONT
pub fn single_step(d: Debuggee, sig: i32) -> Result<bool, DebugFailure>
pub fn get_regs(d: Debuggee) -> Result<Regs, DebugFailure>
pub fn set_regs(d: Debuggee, r: Regs) -> Result<bool, DebugFailure>
pub fn peek_word(d: Debuggee, addr: u64) -> Result<u32, DebugFailure>
pub fn poke_word(d: Debuggee, addr: u64, value: u32) -> Result<bool, DebugFailure>
pub fn read_memory(d: Debuggee, addr: u64, len: u64) -> Result<Vec<u8>, DebugFailure> // word-aligned peek loop bounded cap (e.g. 1 MiB)
pub fn write_memory(d: Debuggee, addr: u64, bytes: [u8]) -> Result<u64, DebugFailure> // read-modify-write word-aligned bounded
pub fn set_breakpoint(mut d: Debuggee, addr: u64) -> Result<bool, DebugFailure> // save original byte, poke int3; duplicate handling documented
pub fn clear_breakpoint(mut d: Debuggee, addr: u64) -> Result<bool, DebugFailure>
```
Also without attaching: `fork`/`PTRACE_TRACEME` launch helper if needed for tests
(`spawn_traced(path, argv)` -> pid with exec stop) may be included.

## Work items
1. Define extern service for Linux libc `ptrace` (variadic signature mapped to a non-variadic
   wrapper? declare `fn ptrace(request: i32, pid: i32, addr: u64, data: u64) -> i64` with
   exact C symbol "ptrace"; x86-64 SysV calling convention matches long ptrace(enum, pid_t,
   void*, void*) for 4 args since glibc wrapper is variadic but ABI passes registers — verify
   with test; for 64-bit register reads pass pointer via `@ptr` / `u64` address of struct
   using std.ffi.Ptr? We can use direct struct returns? Check `blood guide ffi`; may need
   `@repr(C)` struct + pointer. Design carefully and test.)
   Alternative: use inline `extern service` with `ptrace_getregs(pid, ptr)`? No symbol differs;
   use libc `ptrace` wrapper with pointer cast via `std.ffi.Ptr` and `std.Unsafe` if allowed
   (package has ffi). Document FFI approach; keep within pure Blood + libc symbol binding.
2. Implement wait/attach/detach/cont/step with errno propagation into `DebugFailure`.
3. Implement regs struct `@repr(C)` matching `user_regs_struct`; GETREGS/SETREGS.
4. Implement word-aligned peek/poke and byte memory read/write with bounds/caps; breakpoint
   save/restore using PEEKDATA/POKEDATA; avoid trapping on hostile addresses/len=0/overflow;
   guard len cap (1 MiB).
5. Tests (new package): pure struct/status helper tests; live test spawning a child (e.g.
   fork+exec `/bin/true` or `/bin/sleep`) with PTRACE_TRACEME/attach if permitted: attach/wait,
   get_regs (rip nonzero), peek/poke word roundtrip on known memory? (careful modifying child
   stack; use child stopped at entry, patch a breakpoint + clear, continue to exit, wait
   exited), failure paths (invalid pid, invalid address) return Err without hanging; ensure
   all children are reaped/killed on failure (defer cleanup). If the environment disallows
   ptrace (EPERM), tests must still pass by accepting a documented `Err(Attach/Perm)` result
   for live portion while asserting error path correctness (do not silently skip logic bugs).
   Keep tests deterministic and bounded timeouts: use WNOHANG loops with small sleep cap or
   alarm? Don't hang forever; document.
6. Run full gate: `blood check`, `blood test`, `blood lint`, build both binaries.

## Acceptance tests
`packages/blure.debug/ptrace_tests.blood` covering pure helpers + live/error paths as above.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
AArch64/other arch backends, GDB remote protocol, multi-thread enumeration, stack backtrace,
disassembly integration, MCP/TUI debug panels, macOS/Windows.
