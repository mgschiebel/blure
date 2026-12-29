# WS-2.5 — WASM bytecode decoder foundation

## Goal
Decode WebAssembly MVP bytecode into the shared `engine.Instruction` model so WASM modules
loaded by `wasm.blood` can be disassembled once the integrator wires the generic dispatch.

## Background / references
- `packages/engine/wasm.blood` — module loader (sections, imports/exports, code offsets, entry).
- `packages/engine/types.blood` — frozen `Instruction` model (`mnemonic`, `operands`, `size`,
  `bytes`, `target`).
- WebAssembly core spec 1.0 binary format: opcode table, LEB128 (`u32` max 5 bytes, `s64` max
  10 bytes), memarg (`align` log2 + `offset`), block types.
- Reference decoders: `packages/engine/riscv.blood` (decoder shape, `read_upto` loop),
  `packages/engine/aarch64_tests.blood` (synthetic `Image` test fixture).

## File scope
New files only (no shared edits; integration is a separate step):
- `packages/engine/wasm_code.blood`
- `packages/engine/wasm_code_tests.blood`
- `docs/workstreams/WS-2.5-wasm-decoder.md` (this brief)

Must **not** edit `wasm.blood`, `types.blood`, `arch.blood`, MCP/TUI files, status docs or
`handoff.md`; another session integrates.

## Interfaces
```blood
pub fn decode_wasm(bytes: [u8], addr: u64) -> Option<Instruction>
pub fn disassemble_wasm(img: Image, addr: u64, count: u64) -> Vec<Instruction>
```
- `Instruction.size` = bytes consumed; `Instruction.bytes` = a copy of exactly those bytes;
  `Instruction.target` is always `.None` (WASM branches use relative label depth, not an address).
- `disassemble_wasm` reads via `img.read_upto(cur, 16)`, stops at the first truncated or
  undecodable instruction or at the end of the section, and respects `count`.
- Bounds: at most `16` bytes per instruction; `u32` LEB128 at most `5` bytes; `i64` SLEB128 at
  most `10` bytes. Overlong encodings and >32-bit `u32` values return `.None`.

### Operand rendering
- Indices and unsigned immediates: decimal (`local.get 0`, `br 1`).
- `i32.const` / `i64.const`: signed decimal (`i32.const -128`).
- `f32.const` / `f64.const`: raw little-endian bits in hex (`f32.const 0x3f800000`).
- Memory ops: `offset=N align=L` where `L` is the raw log2 alignment from the memarg.
- Blocks: value type (`block i32`, `if f64`, `loop type 3`) or empty.
- `br_table`: space-separated label targets, default last (`0 1 2`).
- `call_indirect`: `type=N table=M`; `memory.size`/`memory.grow`: memory index.

## Work items
1. Bounded LEB128 readers (u32, signed 32/64/33-bit) that reject truncation, continuation past
   the byte cap, and out-of-range `u32` values.
2. Decode control (`unreachable`, `nop`, `block`/`loop`/`if`/`else`/`end`, `br`/`br_if`/
   `br_table`, `return`, `call`, `call_indirect`, `drop`, `select`).
3. Decode variable (`local.get/set/tee`, `global.get/set`), memory loads/stores `0x28..0x3E`
   with memarg, `memory.size`/`memory.grow`, and constants `0x41..0x44`.
4. Decode the contiguous MVP numeric/comparison/conversion range `0x45..0xC4` from name tables.
5. Unknown/prefixed opcodes (`0x06`, `0x12`, `0x1C`, `0x25..0x27`, `0xC5+`, `0xFC/0xFD/0xFE`,
   `0xD0+`) return `.None` without trapping.
6. `disassemble_wasm` fetch loop over a mapped section with the 16-byte window.

## Acceptance tests
`wasm_code_tests.blood` (9 tests) covers: every no-immediate group sample; u32 LEB boundaries
(0/127/128/624485/2^32-1), truncated/overlong/out-of-range LEBs and empty input; signed LEB
constants (`-1`, `-64`, `-128`, i32 min/max, i64 min/max, 10-byte i64); float raw bits and
truncation; memarg alignment/offset LEBs and truncation; block types, branch depths, `br_table`,
`call`, `call_indirect`, memory size/grow; unknown/prefixed/oversized instruction rejection;
multi-instruction `disassemble_wasm` on a synthetic `Image` (addresses, sizes, bytes, count
limits, mid-section start, out-of-section address); stop-on-truncated/undecodable.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
blood build blure.mcp.main -o dist/blure-mcp
blood build blure.tui.main -o dist/blure-tui
```

## Integration notes / limitations
- **Not wired into `engine.disassemble` / `arch_supports_disassembly`** (shared `arch.blood`);
  the integrator adds the `.Wasm` arm calling `disassemble_wasm`.
- `Instruction.target` is never set; analysis/xref work for WASM needs a structural pass that
  tracks block/branch depths.
- Raw decoder: `wasm.blood` code-section addresses point at the function body start (local
  declaration vector), so callers must skip the locals to reach the first opcode.
- Unsupported: `0xFC` saturating truncation + bulk memory, `0xFD` SIMD, `0xFE` atomics,
  reference types, tail calls, exception handling, multi-byte prefixed opcodes, data/code
  section structure above the instruction stream.

## Out of scope
Section/function-aware disassembly, branch target resolution, validation/type checking,
WAT printing, SIMD/atomics/bulk-memory/exception-handling/tail-call proposals, analysis
integration.
