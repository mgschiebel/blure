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
Generation writes 115 fixtures: 20 valid fixtures, 16 deliberately malformed ones, 19 corrupt-header
`*_bad.*` fixtures, and 60 deterministic `*_trunc_01..03.*` truncations.

## Fixtures

Valid fixtures are minimal but structurally complete enough for format detection and
format-specific metadata extraction:

| Format | Valid fixture(s) | Expected `open` / `info.format` | Additional checks |
|---|---|---|---|
| ELF64 | `elf64_valid.bin`, `elf64_rich_valid.bin`, `elf64_be_valid.bin` | `ELF64` | `list_notes` + `elf_tls`; the rich fixture adds `.symtab`/`.strtab`, a GNU build-id note, `.tdata` + `PT_TLS`, and a second `.text` function; the BE fixture is PPC64 with `little_endian=false`, sections, symbols and strings |
| ELF32 LE | `elf32_valid.bin` | `ELF32` | `list_notes` + `elf_tls` (absent), symbols, dynamic section, relocations |
| ELF32 BE | `elf32_be_valid.bin` | `ELF32` | MIPS big-endian (`little_endian=false`) with sections, symbols and strings |
| PE32+ | `pe32plus_valid.bin`, `pe32plus_rich_valid.bin` | `PE` | `pe_exports` + `pe_imports`; the rich fixture has `alpha`/`beta`/`FwdFn` exports (one forwarder) and `KERNEL32.dll` imports (`CreateFileW` + ordinal 9) |
| Mach-O 64 thin/fat | `macho64_valid.bin`, `macho64_fat_valid.bin`, `macho64_exports_valid.bin`, `macho_fat_valid.bin` | `Mach-O 64` | `macho_exports` + graceful `list_objc_classes`; the exports fixture has a dyld export trie (`foo` at `0x100000100`), `macho64_fat_valid.bin` is a fat32 universal header wrapping one x86_64 slice, and `macho_fat_valid.bin` is a fat64 header wrapping x86_64 + aarch64 slices checked through `macho_fat` |
| COFF object | `coff_valid.bin` | `COFF` | sections, relocations, inline + long-name symbols |
| DEX | `dex_valid.bin` | `DEX` | `verify_dex` all true (valid SHA-1/Adler-32), `dex_map_list` items (`header_item`, `string_id_item`, `method_id_item`, `map_list`), `dex_class_defs` (`Lcom/Example;`), `dex_code_info`, `dex_try`, `dex_debug_info` |
| WASM | `wasm_valid.bin`, `wasm_rich_valid.bin` | `WASM` | `wasm_types` (import/export), `wasm_names` (module + function names), and `wasm_sections`; the rich fixture adds table, memory, global, element, data-count and data sections |
| Java class | `java_valid.class` | `Java class` | `java_class_info` valid (`major=52`, `com/example/Test`, superclass, interface, field, method with `Code`, `SourceFile`); engine image has no sections/symbols |
| Intel HEX | `firmware.ihex` | `Intel HEX` | `parse_ihex` valid, 5 records, extended linear address, start address `0x08000010`, EOF, one coalesced segment at `0x10010` size 6 |
| Motorola S-record | `firmware.srec` | `Motorola S-record` | `parse_srec` valid, 5 records, S0 header `HDR`, S1/S2/S3 segments, S7 start address `0x08000000` |
| `ar` archive | `ar64_valid.a` | n/a (`list_archive`) | one member `member.o` at offset 68, size 8 |
| ZIP (stored) | `zip_valid.zip` | n/a (`list_archive`) | one stored member `hello.txt` at offset 0, size 10, fixed timestamp/CRC |

For each valid binary fixture `corpus_check.py` calls `open`, `info`, `list_sections`,
`list_symbols`, `hexdump`, `disassemble` (when the architecture is supported and the fixture is
little-endian), and the format-specific tools above, asserting structured success (`isError`
false), expected key fields, format/arch/endianness metadata, and expected section/symbol names.
Archives are exercised through `list_archive` (they are path-based tools, not openable engine
images). Additional checks cover input-only tools (`demangle_rust`, `assemble`,
`dwarf_expr_eval`), x86-64 `decompile`/`search_rop` on `elf64_valid.bin`, and malformed-file
handling for the path tools (`parse_ihex`, `parse_srec`, `java_class_info`, `pdb_info`,
`macho_fat`), which must return a structured `valid=false` result or a graceful tool error. The
default run performs 122 checks.

Negative fixtures:

- `*_malformed.bin` / `*_malformed.class` / `*_malformed.ihex` / `*_malformed.srec` /
  `*_malformed.a` / `*_malformed.zip`: one per format; must return a graceful tool error
  (`isError` or JSON-RPC error).
- `*_bad.*`: absurd header fields (huge section counts, `ncmds`, `nfat_arch`, DEX `file_size`,
  WASM section length, ZIP EOCD offset, unsupported ELF class markers, Java constant-pool count,
  bad IHEX/S-record checksums); must return a graceful tool error.
- `*_trunc_01..03.*`: each valid fixture truncated at 1 byte, half, and two-thirds of its length.
  Most fail gracefully; where a truncated prefix is still a structurally valid image/archive
  (for example ELF/PE headers, WASM prefix, IHEX/S-record without the final newline, fat header
  with an intact first slice, `ar` with only the magic/truncated member), the runner accepts a
  structured partial result as long as the tool response is well-formed and the server stays
  alive.

After every negative fixture the runner checks `tools/list`; after the whole negative pass it
reopens `elf64_valid.bin` and checks `info` still answers. It also asserts a clean exit (0) on
stdio EOF and no stderr output.

## Deterministic fuzz smoke

`fuzz_parsers.py` uses a fixed seed (`20251230`) and, for each valid fixture, generates 24
mutations cycling through random truncation, header-region bit/byte flips, zeroed blocks, and
`0xFF` blocks. Each variant is written to a temporary file and sent to one persistent
`blure-mcp` process (`open` for binary images, `list_archive` for archives). Every response must
be valid newline-delimited JSON-RPC (tool error or structured success), each request has a
timeout, and the server must remain alive and exit 0. The default run is 480 mutations across the
20 valid fixtures.

## Limitations

- Fixtures are synthetic and intentionally small; they do not replace real-world binary
  coverage from system binaries or the future full parity corpus. The rich ELF intentionally
  omits `.debug_line`/DWARF data to keep the generator compact.
- The Mach-O fat fixtures (`macho64_fat_valid.bin` fat32 and `macho_fat_valid.bin` fat64) are
  accepted by the loader (`open` reports `Mach-O 64` with its `__text` section), but existing
  loader detail/symbol offsets remain slice-relative, so their symbols and `macho_exports` are
  empty and disassembly reads the slice padding as zero bytes. The corpus check asserts the
  open/section metadata and the `macho_fat` slice table for those fixtures and does not treat
  this loader limitation as a parser failure.
- Big-endian ELF fixtures are checked for format, endianness, arch, sections, symbols and
  strings, but disassembly is skipped because the current PPC/MIPS decoders read little-endian
  instruction words. Java class, Intel HEX and S-record images have `arch=unknown` and are
  checked through `open`/`info`/`list_sections` plus their path tools; Java class images have no
  sections.
- `dwarf_cfi` and `macho_unwind` are engine-only modules with unit tests and are not exposed as
  MCP tools, so this corpus check does not call them. The malformed `pdb_info` check reuses a
  non-PDB malformed fixture to verify graceful `valid=false`; no valid PDB fixture is generated.
- Archive fixtures cover metadata only (one `ar` member and one stored ZIP member); nothing is
  extracted, ZIP64 is unsupported, and malformed/incomplete `ar` member headers yield an empty
  entry list rather than a tool error.
- The fuzz smoke is deterministic mutation testing, not coverage-guided fuzzing; it is bounded
  by `--iterations` and does not mutate MCP JSON arguments or tool inputs beyond fixture paths.
- The runner expects newline-delimited JSON-RPC over stdio (the current `blure-mcp` default).
