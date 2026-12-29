# WS-2.4 — ELF `.note.gnu.property` parser

## Goal
Decode ELF GNU property notes (`NT_GNU_PROPERTY_TYPE_0`, name "GNU", type 5) into typed
properties: GNU ABI tag (`GNU_PROPERTY_*_FEATURE_1_AND` flags: IBT/SHSTK), stack size, no-copy
reloc, ISA-needed (x86-64 baseline 0/1/2/3, AArch64 FEAT flags), with bounds-safe handling.

## Background / references
- ELF notes: `readelf`/GNU ABI: `.note.gnu.property` entries are `Elf{32,64}_Nhdr` with name
  `"GNU\0"`, type 5, descriptor = array of `(pr_type: u32, pr_datasz: u32, data[align8])`
  entries aligned to 8 bytes (64-bit) / 4 bytes (32-bit) in descriptor? Spec: properties
  aligned to 8 bytes in 64-bit ELF, 4 bytes in 32-bit; pr_type values:
  `GNU_PROPERTY_STACK_SIZE` 1 (u64/word), `GNU_PROPERTY_NO_COPY_ON_PROTECTED` 2 (no data),
  `GNU_PROPERTY_AARCH64_FEATURE_1_AND` 0xc0000000 (u32 flags bit0 BTI, bit1 PAC),
  `GNU_PROPERTY_X86_FEATURE_1_AND` 0xc0000002 (u32 flags bit0 IBT, bit1 SHSTK),
  `GNU_PROPERTY_X86_FEATURE_2_USED` 0xc0010001 (u32 flags),
  `GNU_PROPERTY_X86_ISA_1_NEEDED` 0xc0008002 (u32 flags bit0 baseline, bit1 v2, bit2 v3),
  `GNU_PROPERTY_X86_ISA_1_USED` 0xc0010002; `GNU_PROPERTY_AARCH64_FEATURE_1_AND` etc.
  Endianness from image.
- `packages/engine/elf_notes.blood` (`parse_elf_notes`, `ElfNote` with `desc: Vec<u8>`,
  format/endian checks), `types.blood`; `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_gnu_property.blood`
- NEW `packages/engine/elf_gnu_property_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-gnu-property.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct GnuProperty {
    pub kind: u32,
    pub datasz: u32,
    pub value: u64,       // integer payload for widths <=8 (LE/BE assembled); 0 otherwise
    pub name: str,        // canonical property name or "GNU_PROPERTY_0x<hex>"
    pub flags: Vec<str>,  // decoded flag names for feature/ISA bitfields (e.g. "IBT", "SHSTK")
}

@derive(Eq, Show)
pub struct GnuProperties {
    pub abi_tag: u32,          // GNU_PROPERTY_X86_ABI? if no ABI tag support leave 0/remove; document
    pub properties: Vec<GnuProperty>,
    pub ibt: bool,
    pub shstk: bool,
    pub pac: bool,
    pub bti: bool,
}

/// Parses a single ELF note descriptor (type 5 "GNU" property array) with endianness/class.
/// Malformed/truncated -> partial properties; never traps.
pub fn parse_gnu_property_desc(desc: [u8], le: bool, bits: u16) -> GnuProperties

/// Reads `.note.gnu.property` (or all NOTE sections of type 5 GNU) from the loaded ELF image.
pub fn elf_gnu_properties(img: Image) -> GnuProperties
```
(Adjust struct to avoid unused fields; keep `properties` + booleans.) Alignment: descriptor
entries: each property header 8 bytes (type, datasz) then data padded to 8 bytes for 64-bit
ELF, 4 for 32-bit; validate datasz <= remaining and alignment padding bounds (avoid overflow on
datasz huge); ignore unknown property kinds but keep in list with name fallback; cap count
(e.g. 4096) and names/value widths; SHT_NOTE section selection can reuse name `.note.gnu.property`
or `parse_elf_notes` from `elf_notes.blood` (same namespace; inspect visibility) and filter
name=="GNU", kind==5; handle both ELF64/32 (bits), little/big endian desc integers. Tests
hand-build desc bytes LE/BE: x86 feature1 IBT+SHSTK, aarch64 PAC/BTI, stack size, no-copy,
unknown property, malformed/truncated/zero datasz/huge datasz/misaligned, cap; synthetic Image
with NOTE section; non-ELF empty; assert properties/flags/booleans and no traps.

## Work items
1. Define structs + canonical name/flag mapping tables.
2. Implement descriptor parser with safe aligned iteration/overflow checks/caps.
3. Implement image helper using sections/notes (endianness/bits from img.info); empty for
   non-ELF/missing.
4. Tests as above.

## Acceptance tests
`packages/engine/elf_gnu_property_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
GNU ABI tag note (type 1) parsing, CET runtime semantics, Mach-O/PE properties, MCP/TUI/loader.
