# WS-2.10 — ESIL-style IL VM foundation

## Goal
A pure-Blood ESIL-style stack evaluator: a small deterministic VM that runs comma-separated
ESIL-ish statements over registers, a byte memory and an operand stack, with CPU-like flags.
It is the foundation for later emulation, decompiler IL and syscall stubs — malformed or
hostile input returns `IlError` instead of trapping, and every resource has a hard cap.

## Background / references
- rizin ESIL (`librz/esil`): comma-separated tokens, pushed operands, `=`, `$`, `?{ }`,
  `[addr]`/`=[addr]` memory forms.
- `docs/ARCHITECTURE.md` (`packages/engine/il/` is the planned IL home; engine is a pure
  library with no UI/MCP types), `docs/DECISIONS.md` (native Blood only, untrusted input).
- `docs/BLOOD_NOTES.md`: no `let mut`, no semicolons, `@derive(...)`, `Result`/`catch` rules.
  Two 0.0.25 facts this module depends on: `u64` arithmetic **traps** on overflow and shifts
  by `>= 64` trap (`shift_out_of_bounds`), so all arithmetic here is explicit wrapping code.

## File scope
- `packages/engine/il.blood` (new) — the VM.
- `packages/engine/il_tests.blood` (new) — tests.
- `docs/workstreams/WS-2.10-esil-vm.md` (this brief).

Must not edit `packages/engine/types.blood`, other engine files, MCP/TUI packages, `README.md`,
`docs/WORKSTREAMS.md` or `handoff.md`; wiring the VM into MCP/TUI, per-arch ESIL lifters,
syscalls and the decompiler are later workstreams.

## Interfaces
```blood
pub struct IlState {
    pub regs: Vec<(str, u64)>   // first write order; unwritten names read 0
    pub memory: Vec<(u64, u8)>  // sparse byte cells; unwritten addresses read 0
    pub stack: Vec<u64>         // operand stack (seeds eval, holds leftovers after it)
    pub carry: bool
    pub zero: bool
    pub sign: bool
}
@derive(Show) pub struct IlError { pub message: str }

pub const MAX_IL_STEPS: u64 = 4096    // tokens per call
pub const MAX_IL_STACK: u64 = 1024    // operand depth
pub const MAX_IL_MEMORY: u64 = 65536  // byte cells
pub const MAX_IL_REGS: u64 = 4096     // registers
pub const MAX_IL_TOKEN: u64 = 64      // bytes per token

pub fn IlState.new() -> IlState
pub fn IlState.reg(state: IlState, name: str) -> u64   // 0 when unwritten
pub fn IlState.mem(state: IlState, addr: u64) -> u64   // 0 when unwritten
pub fn eval_esil(move state: IlState, expr: str) -> Result<IlState, IlError>
```
`eval_esil` takes the state by value and returns the updated state; on `.Err` the caller's
copy is untouched (nothing partially applied is observable). The incoming `stack` seeds the
operand stack, so a caller can push operands and evaluate a single operator.

### Token grammar
Evaluated left to right, comma separated, blanks and empty tokens ignored.

| Token | Meaning |
|---|---|
| `42`, `0x10` | push the number (decimal or `0x` hex; overflow is an error) |
| `rax`, `r0`, `a.b` | push a register value (`[A-Za-z_][A-Za-z0-9_.]*`; unknown reads 0) |
| `+ - * / % & \| ^ << >>` | pop **rhs then lhs**, push `lhs op rhs` |
| `== != < > <= >=` | pop rhs/lhs, push 0/1 and set cmp flags |
| `=`, `:=` | pop value, pop register operand, write it (`rax,42,=`) |
| `+=`, `-=` | same, adding/subtracting the popped value |
| `$`, `dup`, `pop`, `swap` | stack ops |
| `[ADDR]` | load a byte from `ADDR` (number or register) |
| `=[ADDR]` | store the popped value's low byte at `ADDR` |
| `!`, `??` | logical not / truthiness (push 0/1) |
| `?{ ... }` (alias `?`) | pop condition; run the block when non-zero; blocks nest |

Flags: `zero`/`sign` track the last produced value (`sign` = bit 63). `carry` is unsigned
overflow for `+`, borrow for `-`, borrow of `a - b` for comparisons (CPU `cmp` semantics), and
"a 1 bit was shifted out" for `<<`/`>>`; `* / % & | ^ ! ??` clear it and plain `=`/`:=` leave
it alone. Comparisons set flags but push their 0/1 result separately.

Failures (each is `.Err(IlError)`, never a trap): stack underflow, stack/register/memory/step
caps, token too long, unknown token, invalid or overflowing literal, division by zero
(`/` and `%`), assignment without a register operand, unmatched `}`, unterminated conditional.

## Work items
1. Tokenizer: split on commas, trim, drop blanks, cap token length and token count.
2. Classifier: memory forms first (`=[...]`, `[...]`), then operators/keywords, then register
   names, then numbers — so `pop`/`dup`/`swap` are reserved and never registers.
3. Value stack of `{value, name}` so `=` can require the destination operand to have come from
   a register token while arithmetic stays plain `u64`.
4. Explicit wrapping arithmetic (`add_wrap`/`sub_wrap`/`shl_wrap`/`shr_wrap` plus a
   shift-and-add `mul_wrap`) because Blood 0.0.25 traps on overflow and on shifts `>= 64`.
5. Memory: sparse cells, byte store, 0 for unwritten reads, cap checked before insert.
6. Conditionals: depth counter; a false condition skips to the matching `}`, nested blocks
   counted; an unterminated block or stray `}` is an error.
7. Bind all caps in `const`s so tests (and later callers) can rely on the limits.

## Acceptance tests
`packages/engine/il_tests.blood`:
- arithmetic incl. wrapping: `1,2,+`, `0x10,2,*`, `7,2,-`, `9,2,/`, `9,2,%`, `MAX,1,+` → 0
  with `carry`, `0,1,-` → `MAX` with borrow/sign, `MAX,2,*` wrapping, no traps.
- bitwise and shifts: and/or/xor, `1,8,<<`, `0x8000000000000000,1,<<` (carry, zero result),
  `>>`, shift by 64, shift by 0.
- comparisons: `<`, `==`, `>`, `!=`, `<=`, `>=` with the expected 0/1 and `cmp`-style flags.
- stack/register: `$`, `dup`, `swap`, `pop`, unknown register reads 0, `=`, `:=`, `+=`, `-=`,
  and a caller-seeded stack (`[1,2]` + `+` → `[3]`).
- memory: literal and register addresses, store-then-load, unset address reads 0, byte
  truncation, overwrite in place.
- logic/conditionals: `!`, `??`, true/false blocks, arithmetic inside a block, nested blocks,
  nested false block skipping.
- empty and blank expressions are no-ops.
- malformed: underflow, division by zero (`/`, `%`), `0x`, `0xzz`, `1.2`, `zz@`, assignment
  without a register, `dup` on empty, `[bad`, `[0x]`, `=[]`, `}`, unterminated block,
  overflowing literals.
- limits: > `MAX_IL_STEPS` tokens, > `MAX_IL_STACK` pushes and an over-long token all fail.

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

## Out of scope
Per-architecture ESIL lifters (x86-64/AArch64/... → ESIL text), byte-width tracking and
endianness, floating point/SIMD registers, syscall stubs, memory maps/protection, multi-op
`?{ }` else branches, rizin's `=[N]` size suffix (ours is `=[ADDR]`, one byte), register
aliases (`eax` → `rax`), and MCP/TUI exposure.
