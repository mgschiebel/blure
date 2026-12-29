# WS-2.6 — Binary patching foundation (`engine.patch`)

## Goal

Pure-Blood patch API that writes bytes into a loaded `Image` at a virtual address, resolving
addresses through the existing section/file mapping. Validation happens entirely before any
mutation, so a refused patch leaves the image byte-for-byte unchanged. No C/C++ FFI, no
trapping on malformed or overflowing addresses.

## Background / references

- `packages/engine/types.blood` — `Image { data, sections }`, `Section { addr, size, offset,
  kind }`; NOBITS sections (`kind == "NOBITS"`) have no file bytes.
- `packages/engine/bin.blood` — `Image.section_at` / `Image.read_at` are the read-side
  equivalents; this module mirrors their bounds rules on the write side.
- Upstream reference: rizin `rz_io_write_at` / Cutter patch dialog (write into mapped file
  bytes at a virtual address).

## File scope

New files only:

- `packages/engine/patch.blood`
- `packages/engine/patch_tests.blood`
- `docs/workstreams/WS-2.6-patch-api.md`

Not touched: `types.blood`, `bin.blood`, MCP/TUI packages, shared docs/status/handoff. MCP
`patch_bytes` tool wiring and TUI patch command are out of scope for this slice and are left to
the integrating session.

## Interfaces

```blood
@derive(Show) pub struct PatchError { pub message: str }

pub fn patch_bytes(mut img: Image, addr: u64, bytes: [u8]) -> Result<u64, PatchError>
pub fn patch_u16_le(mut img: Image, addr: u64, value: u16) -> Result<u64, PatchError>
pub fn patch_u32_le(mut img: Image, addr: u64, value: u32) -> Result<u64, PatchError>
pub fn patch_u64_le(mut img: Image, addr: u64, value: u64) -> Result<u64, PatchError>
pub fn patched_copy(img: Image, addr: u64, bytes: [u8]) -> Result<Image, PatchError>
```

Contract:

- Success returns the number of bytes written.
- The window `addr .. addr+len` must lie inside a single containing section **and** inside
  `img.data`; the file offset is `section.offset + (addr - section.addr)`.
- Refused: unmapped address, NOBITS section, window crossing the end of the section, window
  outside the file data, section offset + delta overflowing `u64`.
- An empty `bytes` slice succeeds with `0` and does not validate `addr` (documented).
- `patched_copy` clones the image, patches the clone, and leaves the original untouched.
- `patch_*_le` write little-endian regardless of `img.info.little_endian`.

## Work items

1. `Engine.patch_file_offset` (private): validates the window and returns the file offset.
2. `patch_bytes`: validate, then a single `Vec.slice_mut` copy loop; no partial writes.
3. `patch_u16_le` / `patch_u32_le` / `patch_u64_le` via a shared little-endian byte helper.
4. `patched_copy`: `Image.clone()` + `patch_bytes`, returning the clone.

## Acceptance tests

`packages/engine/patch_tests.blood` (synthetic image: `.text` 0x1000/0x10 @ 0x100, `.data`
0x2000/8 @ 0x110, NOBITS `.bss` 0x3000/0x10, 0x200 zero file bytes):

- byte patch writes and reports the count, neighbours untouched;
- u16/u32/u64 little-endian values read back correctly;
- empty patch succeeds with 0 at mapped, unmapped and `u64::MAX` addresses;
- window crossing a section end, including a straddling `patch_u32_le`, is refused and the
  image stays zeroed;
- window outside the file data (truncated section) is refused with no write;
- unmapped address and address `0` are refused with a descriptive message;
- NOBITS section is refused with a `NOBITS` message;
- `patched_copy` patches only the copy and propagates errors;
- sections near `u64::MAX` patch without overflow, an over-long window is refused, and a
  section offset that would wrap reports an overflow error.

## Commands

```sh
export PATH="$HOME/.blood/bin:$PATH"
blood check
blood test packages/engine
blood lint
python3 scripts/check_secrets.py
```

## Out of scope

MCP `patch_bytes` tool, TUI patch/undo commands, undo history, patching NOBITS/virtual-only
memory, big-endian typed helpers, patching by segment, writing patched images back to disk.
