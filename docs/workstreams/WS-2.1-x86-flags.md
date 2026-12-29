# WS-2.1 — x86-64 instruction flag-effects table

## Goal
Add a deterministic flag-effects descriptor for x86-64 instructions (CF/PF/AF/ZF/SF/OF
modified/cleared/set/undefined/preserved) keyed by mnemonic/operands, useful for emulation,
decompiler and CFG analyses.

## Background / references
- `packages/engine/arch.blood` (`decode_x86_64`, `Instruction { mnemonic, operands }`),
  `x86_lift.blood`, `emulate.blood`, `il.blood` flags (`carry/zero/sign` only currently),
  `docs/BLOOD_NOTES.md`.
- Intel SDM flag rules for common instructions (read mnemonic/operand shape; e.g. mov/lea/
  push/pop/pushf/popf etc. preserve flags; add/adc/sub/sbb/cmp/neg/inc/dec set/modify flags;
  and/or/xor/test clear CF/OF and modify PF/ZF/SF/AF?; shl/shr/sar/rol/ror/rcl/rcr modify;
  mul/imul/div/idiv; bt/bts/btr/btc; setcc/cmov/jcc/ret/call/nop; etc.). Use enum per flag
  with `Unchanged`, `Modified`, `Cleared`, `Undefined`, `MaybeModified`? Keep simple and
  accurate for common subset, document uncertainty as `Unknown` where flags depend on operands
  (e.g. some shifts with count 0? x86 shifts 0 preserve/leave flags; use `Unknown` or
  `Conditional` for count-operand shifts; document/test).
- Lifted `emulate` may only use carry/zero/sign; expose all six standard flags.

## File scope
- NEW `packages/engine/x86_flags.blood`
- NEW `packages/engine/x86_flags_tests.blood`
- NEW `docs/workstreams/WS-2.1-x86-flags.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub enum FlagEffect {
    Unchanged
    Modified      // value may change, defined
    Cleared       // forced 0
    Set           // forced 1
    Undefined     // architecturally undefined
    Conditional   // depends on immediate/count/runtime operand (documented)
}

@derive(Copy, Eq, Show)
pub struct FlagEffects {
    pub cf: FlagEffect, pub pf: FlagEffect, pub af: FlagEffect,
    pub zf: FlagEffect, pub sf: FlagEffect, pub of: FlagEffect,
}

/// Flag effects for one decoded x86-64 instruction. Unknown mnemonics -> all Unchanged?
/// No: return all flag fields `Conditional`/`Unknown`? Choose explicit conservative:
/// unknown mnemonics mark all fields `Conditional` (document) so callers don't assume
/// preservation. Operand-shape-sensitive rules (shifts by 1 vs imm/reg, inc/dec preserving
/// CF, logical ops clearing CF/OF and undefined AF, etc.) implemented as documented.
pub fn x86_flag_effects(insn: Instruction) -> FlagEffects

/// Convenience: all-fields helper `FlagEffects.all(effect)` / `FlagEffects.unchanged()` if useful.
```
Suggested flag rules (implement/test exact):
- preserve (all Unchanged): `mov`, `movzx`, `movsx`, `lea`, `push`, `pop`, `xchg`, `nop`,
  `cdqe`/`cdq`/`cqo`? (cdq doesn't affect flags? CDQ doesn't; document), `cpuid`? (not flags),
  `movaps/movups` etc. memory moves, `vzeroupper`, `endbr64`? include common no-flag ops.
- `add/adc/sub/sbb/cmp/neg`: all six Modified (neg: CF other than zero operand; document
  Modified/Conditional?), `inc/dec`: all Modified EXCEPT cf Unchanged; `and/or/xor/test`:
  cf Cleared, of Cleared, af Undefined, pf/zf/sf Modified; `not`: all Unchanged;
  `mul/imul`: cf/of Modified, others Undefined; `div/idiv`: all Undefined; `shl/sal/shr/sar`:
  count operand `imm8 == 0`? parse operand text: if last operand `"1"`/`"0x1"` -> modified
  except? use rules: count known 1 -> cf/of Modified, af Undefined, pf/zf/sf Modified; count
  constant >1 -> of undefined (for some), others Modified; count register/`cl` -> all
  Conditional except? document simple table; `rol/ror/rcl/rcr` similar; `bsf/bsr/tzcnt/lzcnt/
  popcnt`: zf Modified (tzcnt/lzcnt cf Modified, popcnt flags cleared? document); `bt` cf
  Modified; `bts/btr/btc` cf Modified; `cmpxchg` all Modified; `call/ret/jmp/jcc` all
  Unchanged; `setcc` Unchanged; `clc/stc/cmc/cld/std` cf Cleared/Set/Modified/Unchanged;
  unknown -> all fields `Conditional` (conservative distinct from preserve) documented.
- `x86_flag_effects` must not mutate anything/never trap.

## Work items
1. Define enums/struct, helpers; implement mnemonic dispatch covering above groups and
   operand-count handling for shifts/rotates (constant immediate/1 vs register/cl).
2. Tests decode real instructions via `decode_x86_64` and check exact FlagEffects for
   representative ops in each group (mov/lea/push/pop, add/sub/cmp, inc/dec, and/or/xor/test,
   not/neg, mul/div, shl imm1/imm3/cl, shr/sar, rol/ror, bsf/tzcnt/popcnt, bt/bts, setcc/cmov,
   call/ret/jmp/jcc, clc/stc/cmc, unknown mnemonic via manual Instruction); verify fields,
   helpers, no traps.

## Acceptance tests
`packages/engine/x86_flags_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Changing `il.blood` flags model, emulation integration, x86-32/other arch flags, SSE flag
rounding modes, complete SDM table for exotic ops (documented conservative fallback).
