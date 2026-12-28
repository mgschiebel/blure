# WS-2.8 — Itanium C++ demangler

## Goal
Demangle common Itanium C++ ABI (`_Z…`) symbols in pure Blood for ELF/Mach-O symbol tables:
plain/nested names, templates, builtin/compound types, operators, constructors/destructors,
special symbols (`_ZTV`/`_ZTI`/`_ZTS`/`_ZTT`) and function-local names, with malformed input
returning `.None`.

## File scope
- `packages/engine/demangle.blood` (new)
- `packages/engine/demangle_tests.blood` (new)
- `docs/workstreams/WS-2.8-itanium-demangler.md`

## Work items
1. Cursor over mangled strings with recursion/step budget (`steps`, `subs`) to bound hostile
   input; non-`_Z` or truncated encodings return `.None` without trapping.
2. Parse source names, nested names `N…E`, qualifiers (`K`/`V`/`r`/`R`/`O`), template args
   `I…E` (types, literals, packs/expressions) and substitutions `S_`/`S0_`… with abbreviations
   (`St`, `Sa`, `Sb`, `Ss`, `Si`, `So`, `Sd`).
3. Parse builtin/compound types (pointers, references, cv-qualifiers, arrays, function types,
   vendor builtins) and parameter lists; prepend return type for template functions.
4. Handle operators (`pl`, `mi`, `eq`, `ix`, `cl`, `dl`, `nw`, etc.), constructors `C1-C3`,
   destructors `D0-D2` (stripping template args from constructor names), special name prefixes,
   and function-local `Z…E…` names.
5. Tests cover plain/nested/template/operator/ctor/dtor/std/special/local names, non-mangled
   symbols, malformed/truncated inputs and deeply nested hostile input.

## Commands
`blood check`, `blood test packages/engine`, `blood lint`, `python3 scripts/check_secrets.py`,
build both binaries and run both PTY scripts.

## Out of scope
Full Itanium ABI fidelity (all substitutions/vendor extensions/ABI tags), lambda numbering,
Rust/Go/Swift demangling, MCP/TUI integration (handled by a follow-up wave).
