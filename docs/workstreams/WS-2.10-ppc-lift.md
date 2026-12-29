# WS-2.10 — PowerPC instruction → ESIL lifter foundation

## Goal
Lift decoded PowerPC (32/64-bit little-endian decoder output) instructions into ESIL
expressions executable by `engine.eval_esil`, completing the main-architecture lifter set.

## Background / references
- `packages/engine/ppc.blood` (`decode_ppc`, operand style `r0`-`r31`, memory `0x10(r1)`,
  helper `ppc_decode_word`), `ppc_be.blood`, `ppc_fp.blood`.
- `packages/engine/il.blood` (`IlState`, `eval_esil` caps), `x86_lift.blood`,
  `aarch64_lift.blood`, `arm_lift.blood`, `riscv_lift.blood`, `mips_lift.blood` for style.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/ppc_lift.blood`
- NEW `packages/engine/ppc_lift_tests.blood`
- NEW `docs/workstreams/WS-2.10-ppc-lift.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
/// Lifts one decoded PowerPC instruction to an ESIL expression for `eval_esil`.
/// Returns `.None` for unsupported mnemonics/operands (never traps).
pub fn lift_ppc(insn: Instruction) -> Option<str>

/// Decodes and lifts one instruction at `addr` from `img`
/// (`.Ppc` little-endian via decode_ppc; other arches `.None`).
pub fn lift_ppc_at(img: Image, addr: u64) -> Option<str>
```
Minimum subset (document exact covered list + temp policy in header):
- immediate/upper: `li`/`lis`, `addi`/`addic`?/`addis`/`subfic`, `ori`/`oris`/`xori`/
  `xoris`/`andi.`/`andis.`, `cmpwi`/`cmplwi`/`cmpdi`/`cmpldi`, `slwi`/`srwi`/`srawi` aliases
  if decoder emits, shifts `rlwinm`/`rlwimi` if straightforward (document `.None` otherwise)
- register ALU: `add`/`addis`/`subf`/`subfc`/`neg`/`mullw`/`mulld`/`divw`/`divwu`/`and`/`or`/
  `xor`/`nor`/`andc`/`orc`/`eqv`/`slw`/`srw`/`sraw`/`sld`/`srd`/`srad`, `mr` alias
- loads/stores: `lwz`/`lbz`/`lhz`/`lha`/`lwzu`/`lbzu`/`stwu`/`stw`/`stb`/`sth`/`ld`/`std` with
  `off(rA)` memory operands (signed offsets; update forms maybe documented `.None` or
  handled with base update); byte order little-endian and byte assembly via temp regs (token
  <= 64, expression within step cap)
- `nop`/`mr`/branches (`b`, `bl`, `blr`, `beq` etc.) return `.None` (document); `r0` in
  base-register position for D-form means 0 per PPC semantics if implemented—document/test.
- Register naming must match decoder output (`r0`-`r31`).

## Work items
1. Bounded operand parser helpers (comma split, immediates hex/dec/negative, memory `disp(rA)`,
   register parse/canonicalization) with caps and `.None`.
2. Build ESIL expressions for supported ops (assignments `r0,1,=`, `+=`, arithmetic ops,
   compare flags approximated via `?`/arithmetic? document flag handling; memory writes via
   byte loops/temp regs).
3. `lift_ppc_at`: read 4 bytes `img.read_upto(addr,4)`, call `decode_ppc`, `lift_ppc`.
4. Tests decode real LE byte vectors via `decode_ppc` (`addi r3,r3,1`, `lis r4,imm`,
   `lwz r3,0x10(r1)`, `stw`, `add`, `subf`, `mr`, `ori`, `cmpwi`, `lbz`/`stb`), lift and run
   `eval_esil` seeded state asserting registers/memory; unsupported branches/malformed/truncated
   -> `.None` without traps; `lift_ppc_at` synthetic Image.

## Acceptance tests
`packages/engine/ppc_lift_tests.blood` covering item 4.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
FP/Altivec/VSX lifting, branch/control-flow modeling, big-endian wrapper dependency, syscalls,
MCP/TUI/decompiler integration.
