# Standalone test corpus

Self-contained, stdlib-only Python tooling that builds and checks synthetic binary fixtures
without reading `../cutter`, `../rizin`, or any other upstream checkout. Fixtures are generated
byte-for-byte from scripts in this directory; they are not committed upstream data and should
not be checked in. Regenerate them whenever needed.

## Usage

Run from the repository root:

```sh
python3 tests/generate_corpus.py /tmp/blure-corpus
python3 tests/corpus_check.py --mcp dist/blure-mcp --fixtures /tmp/blure-corpus
python3 tests/fuzz_parsers.py --mcp dist/blure-mcp --fixtures /tmp/blure-corpus
```

`generate_corpus.py` accepts a target directory as a positional argument or via `--out`
(default: `tests/generated_corpus`). `corpus_check.py` accepts `--mcp` (default:
`dist/blure-mcp`) and `--fixtures` (default: `tests/generated_corpus`). `fuzz_parsers.py` uses
the same `--mcp` / `--fixtures` defaults plus `--iterations` (default `24`) and `--seed`
(default `20251230`). Build `dist/blure-mcp` before running the checks.

The generator is deterministic: repeated runs produce identical bytes, file names, and output.
Generation writes 73 fixtures: 13 valid fixtures, 9 deliberately malformed ones, 12 corrupt-header
`*_bad.*` fixtures, and 39 deterministic `*_trunc_01..03.*` truncations.

## Fixtures

Valid fixtures are minimal but structurally complete enough for format detection and
format-specific metadata extraction:

| Format | Valid fixture(s) | Expected `open` / `info.format` | Additional checks |
|---|---|---|---|
| ELF64 | `elf64_valid.bin`, `elf64_rich_valid.bin` | `ELF64` | `list_notes` + `elf_tls`; the rich fixture adds `.symtab`/`.strtab`, a GNU build-id note, `.tdata` + `PT_TLS`, and a second `.text` function |
| ELF32 LE | `elf32_valid.bin` | `ELF32` | `list_notes` + `elf_tls` (absent), symbols, dynamic section, relocations |
| PE32+ | `pe32plus_valid.bin`, `pe32plus_rich_valid.bin` | `PE` | `pe_exports` + `pe_imports`; the rich fixture has `alpha`/`beta`/`FwdFn` exports (one forwarder) and `KERNEL32.dll` imports (`CreateFileW` + ordinal 9) |
| Mach-O 64 thin/fat | `macho64_valid.bin`, `macho64_fat_valid.bin`, `macho64_exports_valid.bin` | `Mach-O 64` | `macho_exports`; the exports fixture has a dyld export trie (`foo` at `0x100000100`), the fat fixture is a big-endian universal header wrapping one x86_64 slice |
| COFF object | `coff_valid.bin` | `COFF` | sections, relocations, inline + long-name symbols |
| DEX | `dex_valid.bin` | `DEX` | `verify_dex` all true (valid SHA-1/Adler-32) and `dex_map_list` items (`header_item`, `string_id_item`, `method_id_item`, `map_list`) |
| WASM | `wasm_valid.bin` | `WASM` | `wasm_types` (import/export) and `wasm_names` (module + function names) |
| `ar` archive | `ar64_valid.a` | n/a (`list_archive`) | one member `member.o` at offset 68, size 8 |
| ZIP (stored) | `zip_valid.zip` | n/a (`list_archive`) | one stored member `hello.txt` at offset 0, size 10, fixed timestamp/CRC |

For each valid binary fixture `corpus_check.py` calls `open`, `info`, `list_sections`,
`list_symbols`, `hexdump`, `disassemble`, and the format-specific tools above, asserting
structured success (`isError` false), expected key fields, format/arch metadata, and expected
section/symbol names. Archives are exercised through `list_archive` (they are path-based tools,
not openable engine images).

Negative fixtures:

- `*_malformed.bin` / `*_malformed.a` / `*_malformed.zip`: one per format; must return a graceful
  tool error (`isError` or JSON-RPC error).
- `*_bad.bin` / `*_bad.zip`: absurd header fields (huge section counts, `ncmds`, `nfat_arch`,
  DEX `file_size`, WASM section length, ZIP EOCD offset, unsupported ELF32 endian marker); must
  return a graceful tool error.
- `*_trunc_01..03.*`: each valid fixture truncated at 1 byte, half, and two-thirds of its length.
  Most fail gracefully; where a truncated prefix is still a structurally valid image/archive
  (for example ELF32/PE headers, WASM prefix, `ar` with only the magic/truncated member), the
  runner accepts a structured partial result as long as the tool response is well-formed and
  the server stays alive.

After every negative fixture the runner checks `tools/list`; after the whole negative pass it
reopens `elf64_valid.bin` and checks `info` still answers. It also asserts a clean exit (0) on
stdio EOF and no stderr output.

## Deterministic fuzz smoke

`fuzz_parsers.py` uses a fixed seed (`20251230`) and, for each valid fixture, generates 24
mutations cycling through random truncation, header-region bit/byte flips, zeroed blocks, and
`0xFF` blocks. Each variant is written to a temporary file and sent to one persistent
`blure-mcp` process (`open` for binary images, `list_archive` for archives). Every response must
be valid newline-delimited JSON-RPC (tool error or structured success), each request has a
timeout, and the server must remain alive and exit 0. The default run is 312 mutations across the
13 valid fixtures.

## Limitations

- Fixtures are synthetic and intentionally small; they do not replace real-world binary
  coverage from system binaries or the future full parity corpus. The rich ELF intentionally
  omits `.debug_line`/DWARF data to keep the generator compact.
- The Mach-O fat fixture is accepted by the loader (`open` reports `Mach-O 64` with its
  `__text` section), but existing loader detail/symbol offsets remain slice-relative, so its
  symbols and `macho_exports` are empty and disassembly reads the slice padding as zero bytes.
  The corpus check asserts the open/section metadata for that fixture and does not treat this
  loader limitation as a parser failure.
- Archive fixtures cover metadata only (one `ar` member and one stored ZIP member); nothing is
  extracted, ZIP64 is unsupported, and malformed/incomplete `ar` member headers yield an empty
  entry list rather than a tool error.
- The fuzz smoke is deterministic mutation testing, not coverage-guided fuzzing; it is bounded
  by `--iterations` and does not mutate MCP JSON arguments or tool inputs beyond fixture paths.
- The runner expects newline-delimited JSON-RPC over stdio (the current `blure-mcp` default).
