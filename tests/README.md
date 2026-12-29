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
```

`generate_corpus.py` accepts a target directory as a positional argument or via `--out`
(default: `tests/generated_corpus`). `corpus_check.py` accepts `--mcp` (default:
`dist/blure-mcp`) and `--fixtures` (default: `tests/generated_corpus`). Build `dist/blure-mcp`
before running the check.

The generator is deterministic: repeated runs produce identical bytes and file names.

## Fixtures

Each valid fixture is minimal but structurally complete enough for format detection and basic
metadata extraction:

| Format | Valid fixture | Expected `info.format` |
|---|---|---|
| ELF64 | `elf64_valid.bin` | `ELF64` |
| ELF32 LE | `elf32_valid.bin` | `ELF32` |
| PE32+ | `pe32plus_valid.bin` | `PE` |
| Mach-O 64 thin | `macho64_valid.bin` | `Mach-O 64` |
| COFF object | `coff_valid.bin` | `COFF` |
| DEX | `dex_valid.bin` | `DEX` |
| WASM | `wasm_valid.bin` | `WASM` |

Each format also has a deliberately malformed/truncated counterpart
(`*_malformed.bin`). The runner asserts each malformed fixture receives a graceful tool error
(`isError` or JSON-RPC error), that the `blure-mcp` process stays alive, and that it exits 0 on
stdio EOF. It exits non-zero if any assertion fails.

## Limitations

- Fixtures are synthetic and intentionally small; they do not replace real-world binary
  coverage from system binaries or the future full parity corpus.
- Only the `open` tool is exercised, checking format detection and malformed-input handling,
  not disassembly or analysis on each fixture.
- The runner expects newline-delimited JSON-RPC over stdio (the current `blure-mcp` default).
