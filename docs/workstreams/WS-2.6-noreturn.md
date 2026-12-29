# WS-2.6 — Noreturn function detection utilities

## Goal
Add bounded noreturn detection for analyzed functions: recognize known noreturn symbol/import
names and iteratively infer user functions whose control flow only exits through calls to
noreturn targets (no return/jump-out path).

## Background / references
- `packages/engine/anal.blood` (`Analysis { functions, xrefs }`, `Function { name, addr, size,
  blocks }`, xref kinds Call/Jump/CondJump/Data), `callgraph.blood`/`cfg.blood` style.
- Interprocedural fixpoint: a function is noreturn if every terminal path ends in a Call to a
  known noreturn function (or contains no ret/fallthrough to outside? Keep conservative and
  document precise rule; analyze decoded instructions in blocks to find terminal instructions
  and call targets using existing xrefs + decode helpers).
- Known noreturn names (case-sensitive match or substring with optional leading underscore /
  PLT suffix? keep exact/prefix documented): `exit`, `_exit`, `_Exit`, `abort`, `__stack_chk_fail`,
  `__assert_fail`, `__assert_perror_fail`, `__fortify_fail`, `err`, `errx`, `verr`, `verrx`,
  `longjmp`? (NO, longjmp not noreturn), `pthread_exit`, `thrd_exit`, `quick_exit`, `_Unwind_Resume`,
  `__cxa_throw`, `__cxa_rethrow`, `std::terminate`/`_ZSt9terminatev`, `std::abort`/`_ZSt4abortv`
  (document exact list; include PLT/`@plt` suffix stripping).
- `docs/BLOOD_NOTES.md` (bounds/no `let mut`), `docs/DECISIONS.md`.

## File scope
- NEW `packages/engine/noreturn.blood`
- NEW `packages/engine/noreturn_tests.blood`
- NEW `docs/workstreams/WS-2.6-noreturn.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct NoreturnInfo {
    pub func_addr: u64,
    pub name: str,
    pub reason: str,     // "known_import" | "known_symbol" | "inferred" (document values)
}

/// Returns true when `name` (stripping trailing `@plt`/`__imp_`/leading underscore rules
/// documented) is a known noreturn name.
pub fn is_known_noreturn_name(name: str) -> bool

/// Detects noreturn functions/imports in analyzed image:
/// - known-noreturn symbols (defined or imported) when present in img.symbols,
/// - plus inferred functions from `analysis` whose blocks end only via calls to already-known
///   noreturn targets (no return/unknown terminal), computed as bounded fixpoint.
/// Returns deterministic sorted list (by addr then name), deduped; empty on malformed/non-supported.
pub fn detect_noreturn(img: Image, analysis: Analysis) -> Vec<NoreturnInfo>
```
Precise inference rule to document/test: decode instructions per block via
`img.read_upto`/`decode_x86_64` (or generic `engine.disassemble` for supported arch); a block
is noreturn-terminal if its last instruction is a call whose target resolves to known noreturn
(or an unconditional jump to a noreturn block/function), or a `ud2`/`hlt`/trap? (document
whether counted; optional); a block ending in `ret` or falling through to an unknown address is
not noreturn; a function is inferred noreturn when all reachable exit blocks are noreturn
(and it has at least one block). Limit fixpoint iterations to functions count/16 and total
instructions cap; handle cycles without hanging (`exit(1); while(1){}` etc); unresolved indirect
calls are conservative not-noreturn. If decoding unsupported arch, rely only on known symbols
and document.

## Work items
1. Implement name normalization (strip `@plt`, `@GLIBC...`? keep simple: `@plt`, leading
   `__imp_`, optional leading `_` rules documented) + known list.
2. Collect known noreturn symbols from `img.symbols` (imports/defined) into result map keyed
   addr/name; build call target map from xrefs.
3. Decode blocks/instructions bounded; classify block terminals; iterative infer functions
   using CFG edges/fallthrough/call xrefs; cycle-safe bounded fixpoint.
4. Deterministic sorted dedup output; caps; no traps on empty/malformed/non-x86 images.
5. Tests synthetic Analysis/Image cases: known import/symbol names with variants (`exit`,
   `exit@plt`, `__stack_chk_fail`), function ending only in `call exit; ud2/...` (inferred),
   function with `call exit` in one branch and `ret` in another (not inferred), chain
   A->B->exit fixpoint, cycle of calls without ret (avoid infinite loop; document whether
   inferred? conservative false), indirect call (false), non-x86 empty/malformed bytes,
   caps/empty analysis.

## Acceptance tests
`packages/engine/noreturn_tests.blood` covering item 5.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Wiring into analysis/CFG/decompiler/MCP/TUI, binary-specific noreturn databases beyond small
known list, syscall exit detection, exception/unwind noreturn analysis.
