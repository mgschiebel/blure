# WS-2.6 — Indirect call resolution through GOT/relocations

## Goal
Resolve x86-64 indirect calls that load their target from a RIP-relative GOT/PLT slot
(`call [rip + disp]`) to the slot address and, when the binary's relocations/symbols allow it, to
a symbol name and defined target address. This closes the "no indirect call/jump resolution
(PLT/GOT)" gap recorded for WS-2.6 analysis depth.

## Background / references
- `packages/engine/arch.blood` formats RIP-relative memory operands as `[rip + 0x..]` /
  `[rip - 0x..]` / `[rip]`; `call qword ptr [rip+disp]` decodes to `call [rip + disp]` with
  `Instruction.target == .None`.
- `packages/engine/anal.blood` already computes the RIP-relative target (`rip_target`) and records
  `XrefKind.Data` xrefs for RIP-relative operands; `decode_at` decodes one instruction per arch.
- `packages/engine/bin.blood` (ELF64) and `elf32.blood` populate `Image.relocs` with
  `R_X86_64_GLOB_DAT` / `R_X86_64_JUMP_SLOT` / `R_X86_64_GOTPCREL*` names and `Image.symbols` with
  defined and imported symbols.
- Upstream reference: rizin `rz_analysis_op` PLT/GOT resolution and `rz_bin_reloc` matching.

## File scope
- NEW `packages/engine/resolve.blood`
- NEW `packages/engine/resolve_tests.blood`
- NEW `docs/workstreams/WS-2.6-indirect-call-resolution.md` (this brief)

Does not edit shared files (`anal.blood`, `types.blood`, `bin.blood`, MCP/TUI/docs status). Reuses
the existing `priv` helpers `decode_at` and `rip_target` from `anal.blood` (same package).

## Interfaces
```blood
@derive(Eq, Show)
pub struct ResolvedCall {
    pub from: u64          // address of the `call` instruction
    pub slot: u64          // RIP-relative GOT/PLT slot the call loads from
    pub target: Option<u64> // defined symbol address, when resolvable
    pub symbol: str        // relocation/symbol name, empty when unresolved
}

pub fn resolve_indirect_calls(img: Image, analysis: Analysis) -> Vec<ResolvedCall>
pub fn resolve_indirect_calls_from_xrefs(img: Image, analysis: Analysis) -> Vec<ResolvedCall>
```

- `resolve_indirect_calls` decodes the basic blocks recorded by `analyze` (falling back to the
  function address range when a function has no blocks).
- `resolve_indirect_calls_from_xrefs` reuses `analyze`'s RIP-relative `Data` xrefs and re-decodes
  the source instruction to confirm it is an indirect call; it avoids a full instruction sweep.
- Both deduplicate by `(from, slot)` and sort by `from`.

## Work items
1. Gate on `img.info.arch is .X86_64`; return an empty `Vec` for any other/unknown architecture or
   empty input.
2. For each function, decode instructions in its blocks (or address range) with a bounded budget;
   stop on undecodable bytes or a zero-size instruction.
3. Treat `mnemonic == "call"` with `target == .None` as indirect; compute the slot with
   `rip_target` (`addr + size + disp`).
4. Resolve the slot: first relocation at `reloc.addr == slot` with a non-empty symbol; otherwise a
   symbol defined at `slot`. Set `target` from a defined (non-import, non-zero) symbol with the
   same name.
5. Deduplicate overlapping function ranges and sort by `from`.

## Acceptance tests
`packages/engine/resolve_tests.blood`:
- `ff 15 10 00 00 00` (`call [rip + 0x10]` at 0x1000) with a `R_X86_64_GLOB_DAT` reloc at 0x1016
  for imported `puts`: `from=0x1000`, `slot=0x1016`, `symbol="puts"`, `target=None`.
- Same call with a `R_X86_64_JUMP_SLOT` reloc and a defined `helper` at 0x2000: `target=Some(0x2000)`.
- Unresolved slot: recorded with empty symbol and `target=None`.
- Direct `call rel32` ignored.
- Unknown/empty image and non-x86-64 image return empty.
- Truncated `ff 15` bytes do not trap.
- Xref-based resolution matches instruction scanning.
- Overlapping function ranges deduplicate to one result.
- Real `/bin/ls` under `provide { std.sys.Host }`: at least one indirect call and at least one
  resolved symbol.

## Commands
```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
```

## Out of scope
- Indirect jumps (`jmp [rip + disp]`) and register-indirect calls (`call rax`).
- `R_X86_64_RELATIVE` addend-as-target resolution (local function pointers) and IRELATIVE.
- PLT stub (`jmp [rip+...]` thunk) following and call-graph fusion.
- AArch64 `blr` / MIPS `jalr` / RISC-V `jalr` indirect resolution.
- MCP/TUI exposure of resolved calls (integrator follow-up).
