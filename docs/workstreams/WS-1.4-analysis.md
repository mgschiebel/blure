# WS-1.4 — Analysis core: functions, blocks, xrefs

## Goal

Build the static analysis layer in `packages/engine` that turns disassembly into a function
map: discover functions (from symbols and call targets), split them into basic blocks, and
record xrefs (call/jump/data). This powers `list_functions`, the graph view later, and the
disassembly pane.

## Background / references

- Model: `Function`, `BasicBlock` in `packages/engine/types.blood`; symbols from
  `engine.Image.functions`.
- WS-1.3 x86-64 decoder interface (may land in parallel):
  `engine.decode_x86_64(bytes, addr) -> Option<Instruction>` and
  `engine.disassemble_x86_64(img, addr, count) -> Vec<Instruction>`.
  If WS-1.3 is not merged yet, code against this signature and keep the analyzer format-neutral
  behind a small decode callback or use a temporary minimal x86 stubs with `#[ignore]`-like
  separation — coordinate at integration.
- Upstream rizin: `../cutter/rizin/librz/analyze/` (`fcn.c`, `blocks.c`, `xrefs.c`) for
  behavior reference: functions are seeded by symbols/entry and call targets; blocks split at
  branch targets and after control-flow instructions.

## File scope

Own:

- New files `packages/engine/anal.blood` and `packages/engine/anal_tests.blood` (split into
  `packages/engine/anal/*.blood` if it grows).
- `packages/engine/types.blood`: **additive** changes only (e.g. `Xref { from, to, kind }`,
  `Function.xrefs`? Prefer a separate `Xrefs` result or `Image` fields; document).
- `packages/engine/anal.blood` public API.

Do not edit `cutter.mcp/**` or `cutter.tui/**`. Avoid editing `bin.blood` except append-only
glue if needed.

## Interfaces

Propose and implement (names can be refined; keep them stable once documented):

```blood
/// A cross-reference from one address to another.
@derive(Copy, Eq, Show)
pub struct Xref {
    pub from: u64
    pub to: u64
    pub kind: XrefKind // Call, Jump, CondJump, Data, String maybe
}

@derive(Eq, Show)
pub struct Analysis {
    pub functions: Vec<Function>
    pub xrefs: Vec<Xref>
}

/// Analyzes a loaded image (x86-64 only for now; other arches return symbol-based functions).
pub fn analyze(img: Image) -> Analysis
```

Keep `Function { name, addr, size, blocks }` as defined in types.blood (add fields only with
defaults if truly needed; amend types.blood additively and tell the integrator).

Analysis rules for x86-64 (document choices):

1. Seed functions: defined function symbols (`img.functions()`), entry point
   (`img.info.entry`), and call targets discovered while scanning.
2. For each function, decode linearly following fall-through and conditional/unconditional
   branches; split blocks at branch targets, instructions after jumps/calls? (calls do not
   split blocks, returns do), and at max block/function size to avoid runaway.
3. Xrefs: `call rel32/indirect` → Call xref (direct targets), `jmp`/`jcc` → Jump/CondJump
   xrefs, RIP-relative operands/abs addresses inside data sections → Data xref (best-effort
   parse operand text or extend Instruction later).
4. Bound the work: cap function count/blocks/instructions per function (e.g. 1M instructions
   budget) and avoid infinite loops on overlapping/self-referential code. Malformed bytes stop
   analysis gracefully.
5. Function naming: symbol name if present; else `sub_<hex addr>` (e.g. `sub_401000`).
   Function size = max block end − func addr.

## Work items

1. Define `Xref`/`XrefKind`/`Analysis` types additively in `types.blood` (or `anal.blood` if
   they are module-local; prefer types.blood if MCP DTOs mirror them). Coordinate with
   integrator if types.blood is being edited in parallel.
2. Implement `analyze(img)` for x86-64 with seeded functions + recursive discovery and blocks.
   For non-x86-64 or unsupported decode, fall back to symbol/entry functions with one block
   each (or empty blocks) rather than failing.
3. Implement helpers: `Analysis.function_at(addr) -> Option<u64>`? (return index), `xrefs_to`,
   `xrefs_from` returning slices/Vecs.
4. Tests (use synthetic byte programs crafted as `Image` or raw bytes + a test helper that
   builds an image with one executable section):
   - ELF `/bin/ls`: `analyze` returns non-empty functions, includes symbol functions, entry is
     covered, blocks non-empty, and xrefs include at least one call/jump.
   - Synthetic x86-64 byte program (if decoder available): a function with `call`, conditional
     jump, and `ret` splits into expected blocks and emits expected xref kinds/addresses.
   - Bounds/loop safety: a crafted tiny loop terminates quickly; empty/unknown image yields
     empty analysis without traps.
5. Document complexity/limits and x86-64-only scope in file docs.

## Acceptance tests

- `blood test packages/engine` passes.
- `blood check` + both binary builds pass.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check packages/engine
blood test packages/engine
blood check
blood test
blood build cutter.mcp.main -o dist/cutter-mcp
blood build cutter.tui.main -o dist/cutter-tui
```

## Out of scope

- Data/code xref precision beyond direct branches/calls (rich operand analysis), variables,
  switch tables, calling conventions, types, classes, RTTI, cross-architecture analysis, IL.
- Caching/persistence of analysis results.
