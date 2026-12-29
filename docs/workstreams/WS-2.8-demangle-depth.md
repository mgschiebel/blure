# WS-2.8 — Itanium demangler depth: local/guard/thunk/special names

## Goal
Extend the existing pure-Blood Itanium C++ demangler with common real-world symbol prefixes and
edge cases: GNU guard variables, local/static names, thunks/covariant thunks, special names
(operators, dtors, conversion operators, construction/destruction vtables already partially),
and const/volatile/restrict qualifiers, while keeping malformed-input handling trap-free.

## Background / references
- `packages/engine/demangle.blood` (`demangle(name: str) -> Option<str>`, existing tests in
  `demangle_tests.blood`; read fully before editing).
- Itanium ABI extensions: `_ZGV<encoding>` guard variable (GNU), `_ZZ<function encoding>E<entity>`
  local name, `_ZThn<offset>_<encoding>` non-virtual thunk, `_ZTv<offset>_<encoding>` virtual
  thunk, `_ZTch<offset>_` covariant return thunk, `_ZGTt<encoding>` transaction clones
  (recognize/document; may strip suffix), `_ZTH<encoding>` TLS wrapper, `_ZGR...` reference
  temps; operator names `nw/na/dl/da/ps/ng/ad/de/co/pl/mi/ml/dv/rm/an/or/eo/aS/pL/mI/mL/dV/rM/...`,
  `cv` conversion operator, `ctor/dtor` C1/C2/C3/D0/D1/D2 with template args, `L`/`R` refs,
  `K`/`V`/`r` qualifiers on types/function names, builtin types including `u`/`i` extensions
  and vendor types where straightforward.
- `docs/BLOOD_NOTES.md` (no `let mut`, bounds), `docs/DECISIONS.md`.

## File scope
- `packages/engine/demangle.blood` (edit existing)
- `packages/engine/demangle_tests.blood` (edit existing; keep all existing tests passing)
- NEW `docs/workstreams/WS-2.8-demangle-depth.md` (this brief)

Must not edit other engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`. Do not weaken/delete existing tests.

## Interfaces
Keep existing `pub fn demangle(name: str) -> Option<str>` signature (and any existing helpers).
For wrapper prefixes (`_ZGV`, `_ZTH`, `_ZT*` thunks), return a readable output containing the
demangled inner entity plus a clear prefix/suffix label (e.g. `guard variable for foo()`,
`non-virtual thunk to Foo::bar()`, `virtual thunk to ...`), or document chosen format and
test it. `demangle` still returns `.None` for non-Itanium/unmangled names like `puts`.

## Work items
1. Read existing parser and add prefix handling before normal `_Z` parsing:
   - `_ZGV<encoding>` -> guard variable label
   - `_ZTH<encoding>` -> TLS wrapper label
   - `_ZThn<offset>_`/`_ZTv<offset>_`/`_ZTch<offset>_` thunks -> appropriate label + inner
     demangle
   - `_ZZ<function>E<entity>` local/static name -> `function::entity` readable form
   - `_ZGTt` transaction clone if straightforward (document)
2. Fill operator/special-name/type gaps in existing parser: all common operator codes,
   conversion operators, ref/qualifier handling (`K`/`V`/`r`/`O`), `std` substitutions,
   template args/substitutions already partly covered — add tests for new cases and fix
   defects found.
3. Harden bounds/depth/substitution caps so hostile mangled strings (huge lengths/recursive
   substitutions/missing terminators) return `.None` instead of trapping/looping.
4. Add tests for each new prefix/feature with known-good expected readable strings (use
   standard ABI manglings, e.g. `_ZGV3fooi`, `_ZTH3fooi`, `_ZThn8_N3Foo3barEv`,
   `_ZTv0_n24_N3Foo3barEv`, `_ZZ3fooiE4stat`, operators `_ZN3FooppEv`, `_ZplRK3FooS1_`,
   conversions/ctors/dtors, qualifiers, malformed truncated strings, deeply nested templates)
   while preserving all existing tests.

## Acceptance tests
Expanded `packages/engine/demangle_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
MSVC demangling, Rust/Swift, full libiberty edge parity, MCP/TUI changes.
