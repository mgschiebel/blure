# WS-2.5 — PE load config directory parser foundation

## Goal
Parse PE32/PE32+ load config data directory (index 10) key security/CFG/SEH fields into a
bounded model (security cookie, SEH table/count, guard CF check function/flags/function table
pointer/count, guard address-taken IAT entries, dynamic value relocation table).

## Background / references
- PE load config directory (`IMAGE_LOAD_CONFIG_DIRECTORY32`/`64`), data directory index 10.
  Common fields (offsets depend on Size field; parse up to available size): Size u32,
  TimeDateStamp u32, Major/MinorVersion u16, GlobalFlagsClear/Set u32, CriticalSectionDefault
  Timeout u32, DeCommitFreeBlockThreshold (ptr-size), DeCommitTotalFreeThreshold, LockPrefix
  Table VA, MaximumAllocationSize (ptr), VirtualMemoryThreshold (ptr), ProcessAffinityMask
  (ptr), ProcessHeapFlags u32, CSDVersion u16, DependentLoadFlags u16, EditList ptr,
  SecurityCookie ptr, SEHandlerTable ptr (32-bit only), SEHandlerCount (32-bit only),
  GuardCFCheckFunctionPointer ptr, GuardCFDispatchFunctionPointer ptr, GuardCFFunctionTable
  ptr, GuardCFFunctionCount, GuardFlags u32 (plus newer fields optional).
- `packages/engine/pe.blood`/`pe_detail.blood`/`pe_exports.blood` PE header/section/RVA
  mapping styles and synthetic fixture tests; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/pe_load_config.blood`
- NEW `packages/engine/pe_load_config_tests.blood`
- NEW `docs/workstreams/WS-2.5-pe-load-config.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct PeLoadConfig {
    pub size: u32,
    pub security_cookie: u64,
    pub seh_table: u64,          // 0 when absent/PE32+
    pub seh_count: u64,
    pub guard_cf_check: u64,
    pub guard_cf_dispatch: u64,
    pub guard_cf_table: u64,
    pub guard_cf_count: u64,
    pub guard_flags: u32,
    pub guard_address_taken_iat: u64,
    pub guard_address_taken_iat_count: u64,
    pub dynamic_value_reloc_table: u64,
}

/// Parses PE load config directory; `.None` for non-PE/missing/truncated/invalid.
/// Handles both PE32 and PE32+ layouts by optional header magic and directory Size bounds.
pub fn parse_pe_load_config(img: Image) -> Option<PeLoadConfig>
```
All reads bounds-checked via PE header/data-directory/section mapping; use directory `Size`
to bound field reads (older/smaller structs: missing trailing fields become 0; do not read past
Size or file); reject impossible sizes (< minimal? return None if header unreadable); PT
field width from PE class; no string reads; caps/overflow guards; never traps. Document exact
field offsets/layout used for 32/64 in header comment and tests.

## Work items
1. Self-contained/get same-namespace PE header/optional-header magic/data directory RVA+size/
   RVA-to-file mapping helper (do not edit other files).
2. Parse load config struct fields at documented offsets for 32/64, checking each read against
   min(directory_size, remaining bytes); populate optional trailing fields only when size covers
   them; keep default 0.
3. Tests synthesize minimal PE32+ load config directory with full and truncated sizes, verify
   fields; PE32 layout with SEH fields; non-PE/missing directory/out-of-bounds/zero size/
   absurd size; assert None or zeroed trailing fields as documented and no traps.

## Acceptance tests
`packages/engine/pe_load_config_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
Applying CFG/SEH/security cookie semantics, certificate/table contents, newer hotpatch/enclave
fields beyond listed, MCP/TUI/loader wiring.
