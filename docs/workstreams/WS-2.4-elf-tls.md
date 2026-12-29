# WS-2.4 — ELF PT_TLS segment parser

## Goal
Parse the ELF `PT_TLS` program header (p_type 7) from raw ELF data/loaded images into TLS
template info: file offset, virtual address, file size, memory size, alignment, and flags
(template bytes readable), for ELF64 and ELF32 with endianness.

## Background / references
- ELF header layout: `e_phoff`, `e_phentsize`, `e_phnum` (ELF64 offsets 0x20 u64, 0x36 u16,
  0x38 u16; ELF32 0x1C u32, 0x2A u16, 0x2C u16); program header layout: ELF64
  `p_type u32, p_flags u32, p_offset u64, p_vaddr u64, p_paddr u64, p_filesz u64, p_memsz u64,
  p_align u64` (56 bytes); ELF32 `p_type u32, p_offset u32, p_vaddr u32, p_paddr u32,
  p_filesz u32, p_memsz u32, p_flags u32, p_align u32` (32 bytes). `PT_TLS` = 7.
  `p_filesz <= p_memsz` usually; template bytes at p_offset..p_offset+p_filesz; BSS tail
  p_memsz - p_filesz; alignment validation; multiple PT_TLS unlikely but take first/emit all?
  Use first (document) or Vec; expose one struct Option.
- `packages/engine/elf_notes.blood`/`elf_hash.blood` section style; `types.blood` (`Image`
  format bits/endianness/data); `docs/BLOOD_NOTES.md`.

## File scope
- NEW `packages/engine/elf_tls.blood`
- NEW `packages/engine/elf_tls_tests.blood`
- NEW `docs/workstreams/WS-2.4-elf-tls.md` (this brief)

Must not edit existing engine files, MCP/TUI packages, `README.md`, `docs/WORKSTREAMS.md`,
`docs/ARCHITECTURE.md` or `handoff.md`.

## Interfaces
```blood
@derive(Copy, Eq, Show)
pub struct ElfTlsInfo {
    pub offset: u64,
    pub vaddr: u64,
    pub filesz: u64,
    pub memsz: u64,
    pub align: u64,
    pub flags: u32,         // p_flags
    pub template: Vec<u8>,  // copied p_filesz bytes (bounded; empty if not mappable/truncated?)
}
```
(Arrays inside struct break Copy? Vec is ref-like likely can Copy? Avoid Copy derive if compiler
complains; use Eq,Show as needed.) 
```blood
/// Parses the first PT_TLS program header from raw ELF bytes (`le`/`bits` from header magic/
/// class/endianness or passed; prefer parse from raw data detecting EI_CLASS/EI_DATA).
pub fn parse_elf_tls(data: [u8]) -> Option<ElfTlsInfo>

/// Loaded image helper: uses img.data and img.info.bits/little_endian (ELF only; None otherwise).
pub fn elf_tls(img: Image) -> Option<ElfTlsInfo>
```
Bounds/caps: validate ELF header magic/length, e_phoff/e_phentsize >= expected (56/32; accept
larger phentsize by stride), e_phnum cap (e.g. 65536), ph table bounds overflow-safe; check
p_offset+p_filesz within data before copying template; cap template size (e.g. 1 MiB; if larger
return `template` empty or truncated with documented rule; prefer template empty + sizes still
parsed? Or copy up to cap and document truncation; choose cap 1 MiB and if filesz > cap keep
sizes and empty template? Document/test). p_filesz > p_memsz: still return parsed fields (no
validation error) or None? Document/test; alignment 0/invalid accepted as raw value. Endianness
from raw ELF header EI_DATA (1 LE, 2 BE; invalid -> None); bits from EI_CLASS (1->32, 2->64;
invalid -> None); for `elf_tls(img)` use img.info bits/endianness per interface (or parse magic
class bytes; document). Tests build synthetic ELF64/ELF32 headers+program headers LE/BE with
PT_TLS among other segments (PT_LOAD/PT_NOTE), template bytes, checked fields/template; no TLS
-> None; truncated/out-of-bounds/overflow/huge p_filesz cap; invalid class/endianness; synthetic
Image helper; assert no traps.

## Work items
1. Implement raw ELF header/program-header field readers (endian/class aware, bounds safe).
2. Scan for PT_TLS first; extract fields/template with caps; implement image helper.
3. Tests as above.

## Acceptance tests
`packages/engine/elf_tls_tests.blood`.

## Commands
`blood check`, `blood test`, `blood lint`, build both binaries before reporting done.

## Out of scope
TLS module relocations init-image semantics, loader TLS mapping, `.tdata`/`.tbss` section
interpretation, MCP/TUI.
