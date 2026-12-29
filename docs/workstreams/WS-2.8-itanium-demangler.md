# WS-2.8 — Itanium C++ demangler

## Goal
Demangle common Itanium C++ ABI (`_Z…`) symbols in pure Blood for ELF/Mach-O symbol tables:
plain/nested names, templates, builtin/compound types, operators, constructors/destructors,
special symbols (`_ZTV`/`_ZTI`/`_ZTS`/`_ZTT`, `_ZGV` guard variables) and function-local names,
with malformed input returning `.None`.

## File scope
- `packages/engine/demangle.blood` (new)
- `packages/engine/demangle_tests.blood` (new)
- `docs/workstreams/WS-2.8-itanium-demangler.md`

## Work items
1. Cursor over mangled strings with recursion/step budget (`steps`, `subs`) to bound hostile
   input; non-`_Z` or truncated encodings return `.None` without trapping.
2. Parse source names, nested names `N…E`, qualifiers (`K`/`V`/`r`/`R`/`O`), template args
   `I…E` (types, literals, packs/expressions) and substitutions `S_`/`S0_`… (base-36 ids)
   with abbreviations (`St`, `Sa`, `Sb`, `Ss`, `Si`, `So`, `Sd`). Candidate order follows the
   ABI: template name, argument types, instantiated type; `St` adds name + type, `Sa`/`Sb`
   only the type, `Ss`/`Si`/`So`/`Sd` add nothing, substitution-sourced nested components add
   no prefix candidate.
3. Parse builtin/compound types (pointers, references, cv-qualifiers, arrays, function types,
   `D` builtins, vendor builtins) and parameter lists; prepend return type for template
   functions and for `St`/`Sa`/`Sb` template-ids.
4. Handle operators (`pl`, `mi`, `eq`, `ix`, `cl`, `cv`, `dl`, `nw`, etc.), constructors
   `C1-C3`, destructors `D0-D2` (constructor names use the class's last path segment),
   special name prefixes, guard variables, and function-local `Z…E…` names.
5. Tests cover plain/nested/template/operator/ctor/dtor/std/special/local names, non-mangled
   symbols, malformed/truncated inputs and deeply nested hostile input.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries and run both PTY scripts.

## Out of scope
Full Itanium ABI fidelity (transaction clones `_ZGTt`, thunks `_ZTv`/`_ZTh`, all vendor
extensions/ABI tags), substituting concrete template arguments for `T_` parameters, enum
literal casts (`L…E` prints the numeric value), lambda numbering, Rust/Go/Swift demangling,
MCP/TUI integration (handled by a follow-up wave). Deeply nested template substitution ids can
resolve differently from libiberty; unresolvable ids return `.None` rather than trapping.
