# WS-2.6 — Calling-convention / ABI descriptors foundation

## Goal
Add pure ABI/calling-convention descriptor tables and helpers (argument/return registers,
callee-saved registers, stack alignment, shadow space, register widths, default convention per
arch) for x86-64 SysV, x86-64 Win64, x86 cdecl, x86 stdcall/fastcall/thiscall, AArch64 AAPCS64,
ARM AAPCS32, MIPS O32/N64, PPC SysV, RISC-V LP64/LP64D; useful for lifter/emulation/decompiler.

## Background / references
- `packages/engine/types.blood` (`Arch` enum), `x86_lift.blood`/`aarch64_lift.blood`/
  `arm_lift.blood`/`riscv_lift.blood`/`mips_lift.blood`/`ppc_lift.blood` reg naming conventions,
  `docs/DECISIONS.md` (native Blood), `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/abi.blood`
- NEW `packages/engine/abi_tests.blood`
- NEW `docs/workstreams/WS-2.6-calling-conventions.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum AbiKind {
    SysV64, Win64, Cdecl, Stdcall, Fastcall, Thiscall,
    Aapcs64, Aapcs32, MipsO32, MipsN64, PpcSysV, RiscvLp64, Unknown
}

@derive(Eq, Show)
pub struct AbiInfo {
    pub kind: AbiKind,
    pub pointer_bits: u16,            // 32/64
    pub arg_regs: Vec<str>,           // integer/pointer arg regs in order (empty = stack)
    pub float_arg_regs: Vec<str>,     // FP arg regs in order
    pub return_regs: Vec<str>,        // integer return regs (e.g. rax/rdx)
    pub float_return_regs: Vec<str>,
    pub callee_saved: Vec<str>,       // register names preserved across calls (subset used by decoder naming)
    pub caller_saved: Vec<str>,
    pub stack_alignment: u64,         // 16 typical
    pub shadow_space: u64,            // Win64 32, others 0
    pub red_zone: u64,                // SysV64 128, others 0
    pub uses_registers_for_args: bool,
}

/// Default/most common ABI for an architecture (arch bits context).
pub fn default_abi(arch: Arch) -> AbiKind
/// Full descriptor for a known ABI kind; Unknown returns minimal empty descriptor.
pub fn abi_info(kind: AbiKind) -> AbiInfo
/// Maps an argument index to the register name (or `.None` if passed on stack);
/// float controls integer vs FP register lists; bounds-safe.
pub fn arg_register(kind: AbiKind, arg_index: u64, is_float: bool) -> Option<str>
/// All x86-64/x86/other families' candidate ABIs for explicit selection (e.g. Win64 override).
pub fn abi_candidates(arch: Arch) -> Vec<AbiKind>
```
Use register names matching the lifters/decoders (`rdi/rsi/rdx/rcx/r8/r9`, `rax`, `rdx`,
`rcx/r9/r8`, `x0`-`x7`/`v0`-`v7`, `r0`-`r3`, `a0`-`a7`/`fa0`-`fa7`, `r3`-`r10`, [rv x10-17]).
Document conventions used for ARM/MIPS/PPC where target-specific details vary (e.g. MIPS O32
$a0-$a3 = `a0`-`a3`, RV `a0`-`a7`). Deterministic vectors in table order; no traps for
arbitrary arg_index; empty descriptor for Unknown; clone safely.

## Work items
1. Define AbiKind/AbiInfo and build descriptors for all listed kinds with accurate pointer
   bits, registers, alignment/shadow/red zone, callee/caller saved lists.
2. Implement default_abi/abi_candidates (x86-64 default SysV64 with Win64 candidate; x86
   cdecl default + others; AArch64 Aapcs64; Arm Aapcs32; Mips MipsO32/N64 candidates; Ppc
   PpcSysV; Riscv RiscvLp64; Unknown -> [Unknown]).
3. Implement arg_register/float handling; return `.None` for out-of-range/stack args; tests
   verify boundary indices (6th/7th x86-64 SysV, 4th/5th Win64, x0-x7, a0-a7) and float lists.
4. Tests verify each AbiInfo fields (counts, first/last regs, alignment/shadow/redzone), default/
   candidates for all Arch variants, arg_register index 0/last/overflow, only one ABI per kind
   consistent, unknown descriptor behavior; no traps.

## Acceptance tests
`packages/engine/abi_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Variadic ABI nuances, SysV classification/sret, stack layout simulation, decompiler parameter
inference, MCP/TUI wiring.
