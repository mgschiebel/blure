# Release checklist

## v0.5.0 highlights (2026-12-30)

Waves 33-34: MCP wave32 tools (`list_data_xrefs`, `pdb_types`, `search_rop_aarch64`,
`backtrace`) + `firmware_hints`/`dex_class_data` (161 tools); TUI signatures/data xrefs/
`:dbg bt` local+remote via new `/rpc/debug/backtrace` + `/rpc/data_xrefs`; AArch64 dataflow;
RISC-V/ARM/MIPS/WASM decompilers; ARM/SPARC dispatch; x86-64 EVEX/AVX-512 subset; raw firmware
builder/hints; JVM bytecode disassembler; DEX class_data parser; SPARC decoder/lifter; DWARF
type DIE parser; remote/PTY/corpus/fuzz gates green.

## v0.4.0 highlights (2026-12-30)

Waves 29-32: daemon `/rpc/debug/*` endpoints + TUI remote debug; 6502/Z80/AVR/m68k ESIL
lifters and emulation; AArch64 structured decompiler + crypto/atomics dispatch; DWARF CFI
parser/evaluator + single/multi-frame backtrace walker; Mach-O compact unwind; RISC-V atomics;
PE Rich header; PDB DBI/CodeView symbols + TPI types; function signature inference; AArch64
ROP search; data/string xref scanner; TUI Plugins pane + `:plugin` commands; x86 assembler
SSE/AVX depth; corpus 122 checks/480 mutations + MCP malformed-arg fuzz smoke; 155 MCP tools.

## v0.3.0 highlights (2026-12-30)

Waves 25-28: 6502/Z80/m68k decoders; big-endian ELF and Java/Intel-HEX/S-record loaders;
PDB/MSF parser; GDB RSP codec/client/transport buffer; Linux syscall tables; glibc heap chunks;
x86-64 assembler + AVX2/BMI; Rust legacy/v0 demangler; Mach-O fat/code-signature/Objective-C
metadata; AArch64 atomics; WASM data sections; ELF core notes/basefind/ELF debuglink;
structured decompiler with CFG/type/expression passes and TUI Pane; runtime TUI themes/keymaps
and live Debug pane/commands; 12+ MCP tools (146 total) plus live ptrace `live_debug_*`; SSE
POST responses + session isolation; plugin manifest/registry foundation; expanded 73-fixture
corpus + fuzz smoke in CI.

Pre-1.0 releases follow `0.x.y` semver. **1.0.0 is blocked** until Blood reaches GA and its
TLS/crypto stack is GA/audited (see `docs/DECISIONS.md`); the release workflow rejects `v1.*`
tags for that reason.

## Before tagging

1. `main` is green in CI (`blood check`, `blood lint`, `blood test`, both binary builds, MCP
   stdio smoke, standalone fixture corpus, both headless PTY scripts).
2. Version bumped in all four `packages/*/package.blood` manifests and MCP server identity;
   `README.md`/`handoff.md` status counts agree with the test output.
3. `python3 scripts/check_secrets.py` passes; no binaries in `dist/` are committed.
4. Release notes summarize workstreams since the last tag and list known limitations/risks
   (pre-alpha Blood 0.0.25, TLS/crypto unaudited).
5. Tag and push: `git tag -a v0.x.y -m "blure v0.x.y" && git push origin v0.x.y`.

## Automated publish

`.github/workflows/release.yml` runs on `v*` tags and:

1. rejects `v1.*` tags (1.0.0 gate);
2. reruns secret scan, package fetch, check, lint, tests, and builds both binaries;
3. runs the standalone fixture corpus check and both headless PTY scripts;
4. packages `blure-mcp` / `blure-tui` with docs into `blure-vX.Y.Z-linux-x86_64.tar.gz`,
   writes `SHA256SUMS`, and uploads both to the GitHub release.

## Manual smoke (release host)

- `./blure-mcp` initialize/tools/list/open `/bin/ls`;
- `./blure-tui /bin/ls` renders panes and exits cleanly;
- verify `sha256sum -c SHA256SUMS`.
