# Decisions log

Recorded from the maintainer before starting the multi-wave autonomous port. These are the
defaults for all future work unless explicitly revised here.

| Topic | Decision |
|---|---|
| Project name | **blure** — Blood Language Universal Reversing Everything (`github.com/mgschiebel/blure`). |
| Versioning | Semantic versioning while pre-1.0 (`0.x.y`). **1.0.0 is blocked** until the Blood language reaches GA and TLS is GA/audited; no release may declare 1.0 on unaudited crypto/TLS. Tags: `v0.1.0` (initial pre-alpha), `v0.2.0` (multi-arch/format/MCP/TUI waves). |
| Definition of done | Full rizin + Cutter parity: all formats/arches, debugger, decompiler, all Cutter panes/dialogs/plugins, native Blood implementations. |
| Architectures | All rizin arches. Order: x86-64 → AArch64 → x86 (32) → ARM/Thumb → MIPS/RISC-V/PPC → WASM/6502/others. |
| Binary formats | Finish ELF64 detail + ELF32, PE detail, Mach-O detail first; then DEX, COFF, WASM, raw/firmware, archives; all formats for 1:1 parity by the end. |
| Decompiler | Native Blood decompiler (own IR + type recovery + pseudo-C output); basic version first, expand toward parity. |
| Debugger | Linux + macOS + Windows parity target. Development/verification on Linux (all Linux arch targets); macOS/Windows backends are implemented for parity but marked unverified until run on those hosts. GDB remote protocol included. |
| Plugins | New native Blood plugin API + Lua scripting (`pkg/lua`). No Cutter Python/C++ plugin compatibility. |
| Command console | New Blood-native command syntax (no rizin command-language compatibility). Structured MCP tools remain the primary automation interface. |
| Projects/config | Own native format (TOML/JSON). No rizin `.rzdb` compatibility. |
| Remote security | Full authentication + TLS now, using Blood TLS/TLS packages. Returns: auth tokens required for remote/daemon clients; TLS mandatory for non-loopback binds. Security note: Blood crypto/TLS are unaudited pre-alpha; risk accepted and documented in SECURITY.md. |
| Target platforms | Linux only for development and verification (x86-64 primary; all Linux architectures where Blood targets them). macOS/Windows are not required build/verification targets at this time. |
| Git workflow | Commit per completed workstream to `main`; initial foundation commit now. |
| Test references | `../cutter` and `../rizin` may be used as behavioral reference and test-vector source. Must create our own self-standing test framework/corpus after upstream conversion as part of waves; required by end of port (no runtime dependency on upstream trees). |
| Next-wave priority | Protocol/daemon/remote + TUI connect first, then engine depth/breadth. |

## Standing engineering rules

- Native Blood only; no FFI/C linking to upstream Cutter/rizin libraries.
- New workstreams get headless tests; parser/MCP inputs are untrusted; no weakened tests.
- `blood check`, `blood test`, `blood lint`, and building both binaries must pass at each commit.
- Record compiler/package gotchas in `docs/BLOOD_NOTES.md`.
- Record deviations or new decisions here.

## End-of-port test corpus requirement

Until the port completes, upstream `../cutter` and `../rizin` test inputs/vectors may be consulted
and converted into our tests. A standalone test kit (fixtures + generator/runner that lives in
this repo and does not read upstream checkouts) is required as part of the waves and before "full
port complete" is declared.
