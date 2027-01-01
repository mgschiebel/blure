#!/usr/bin/env python3
"""Deterministic parser fuzz smoke for blure-mcp.

Generates a fixed number of deterministic mutations per valid corpus fixture
(random truncation, header bit/byte flips, zeroed blocks, and 0xFF blocks),
writes each to a temp file, and sends it to one persistent blure-mcp process.
Binary fixtures go through `open`; archive fixtures go through `list_archive`
and path-tool fixtures (ELF core, PDB) go through their path-based MCP tool.
Fixtures with `post_tools` additionally exercise those tools on the opened
image (for example dotnet_tables/dotnet_method_bodies, dex_annotations,
wasm_detail and macho_objc_meta) when `open` succeeds.

Every response must be valid JSON-RPC (a tool error or a structured success)
and the server must stay alive. Fixed RNG seed: repeated runs are identical.

Usage: python3 tests/fuzz_parsers.py [--mcp PATH] [--fixtures DIR]
       python3 tests/fuzz_parsers.py [--mcp PATH] [FIXTURE_DIR]
"""
import argparse
import json
import os
import random
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_check  # noqa: E402
import generate_corpus  # noqa: E402

DEFAULT_SEED = 20251230
DEFAULT_ITERATIONS = 24
MUTATIONS = ("truncate", "flip", "zero", "ff")


class FuzzFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise FuzzFailure(message)


def mutate(rng, data, index):
    kind = MUTATIONS[index % len(MUTATIONS)]
    if not data:
        return kind, b""
    out = bytearray(data)
    if kind == "truncate":
        cut = rng.randrange(0, len(out))
        return kind, bytes(out[:cut])
    if kind == "flip":
        region = min(len(out), 128)
        flips = rng.randint(1, 4)
        for _ in range(flips):
            pos = rng.randrange(0, region)
            out[pos] ^= 1 << rng.randrange(0, 8)
        return kind, bytes(out)
    if kind == "zero":
        start = rng.randrange(0, len(out))
        max_len = min(len(out) - start, 64)
        length = rng.randint(1, max_len) if max_len > 0 else 0
        out[start:start + length] = b"\x00" * length
        return kind, bytes(out)
    region = min(len(out), 128)
    start = rng.randrange(0, region)
    max_len = min(region - start, 16)
    length = rng.randint(1, max_len) if max_len > 0 else 0
    out[start:start + length] = b"\xff" * length
    return kind, bytes(out)


def steps_for(spec, path):
    kind = spec["kind"]
    if kind in ("ar", "zip"):
        return [("list_archive", {"path": path})]
    if spec.get("path_tool"):
        tool = spec["path_tool"]
        arguments = {"path": path}
        if tool == "pdb_lookup":
            arguments["rva"] = 4112
        return [(tool, arguments)]
    steps = [("open", {"path": path})]
    for tool in spec.get("post_tools", []):
        steps.append((tool, {}))
    return steps


def validate_response(resp, tool):
    require(isinstance(resp, dict), "response is not a JSON object")
    require(resp.get("jsonrpc") == "2.0", f"bad jsonrpc version: {resp.get('jsonrpc')!r}")
    if "error" in resp:
        err = resp["error"]
        require(isinstance(err, dict), "JSON-RPC error is not an object")
        require("code" in err and "message" in err, f"malformed JSON-RPC error: {err!r}")
        return "error"
    require("result" in resp, "JSON-RPC response has neither result nor error")
    result = resp["result"]
    require(isinstance(result, dict), "tool result is not an object")
    if result.get("isError"):
        return "tool_error"
    data = corpus_check.structured_content(resp)
    require(isinstance(data, dict), f"{tool}: success result missing structured content")
    if tool == "open":
        require(isinstance(data.get("format"), str), "open success missing format")
    elif tool == "list_archive":
        require(isinstance(data.get("entries"), list), "list_archive success missing entries")
    elif tool in ("core_debug_info", "pdb_lookup", "pdb_summary", "dotnet_tables"):
        require(data.get("valid") is True, f"{tool}: success result not valid")
    elif tool == "wasm_detail":
        require(isinstance(data.get("valid"), bool), "wasm_detail success missing valid flag")
    elif tool == "dotnet_method_bodies":
        require(isinstance(data.get("summary"), dict)
                and isinstance(data.get("bodies"), list),
                "dotnet_method_bodies success missing summary/bodies")
    elif tool == "dex_annotations":
        require(isinstance(data.get("annotations"), list)
                or isinstance(data.get("directories"), list),
                "dex_annotations success missing annotation arrays")
    elif tool == "macho_objc_meta":
        require(isinstance(data.get("classes"), list),
                "macho_objc_meta success missing classes")
    return "ok"


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_fixtures = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_corpus")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mcp", default=os.path.join("dist", "blure-mcp"),
                        help="path to blure-mcp binary (default: dist/blure-mcp)")
    parser.add_argument("--fixtures", default=None, help="fixture directory")
    parser.add_argument("fixtures_pos", nargs="?", default=None, help="fixture directory")
    parser.add_argument("--iterations", type=int, default=DEFAULT_ITERATIONS,
                        help=f"mutations per valid fixture (default: {DEFAULT_ITERATIONS})")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED,
                        help=f"RNG seed (default: {DEFAULT_SEED})")
    args = parser.parse_args()

    if args.iterations < 1:
        print("error: --iterations must be at least 1", file=sys.stderr)
        return 2
    mcp_path = args.mcp if os.path.isabs(args.mcp) else os.path.join(root, args.mcp)
    fixture_dir = args.fixtures or args.fixtures_pos or default_fixtures
    fixture_dir = fixture_dir if os.path.isabs(fixture_dir) else os.path.join(root, fixture_dir)

    if not os.path.isfile(mcp_path):
        print(f"error: blure-mcp binary not found: {mcp_path}", file=sys.stderr)
        return 2
    valid_specs = [spec for spec in generate_corpus.FIXTURES if not spec["malformed"]]
    missing = [spec["name"] for spec in valid_specs
               if not os.path.isfile(os.path.join(fixture_dir, spec["name"]))]
    if missing:
        print(f"error: missing fixtures in {fixture_dir}: {', '.join(missing)}", file=sys.stderr)
        print("run: python3 tests/generate_corpus.py " + fixture_dir, file=sys.stderr)
        return 2

    rng = random.Random(args.seed)
    client = corpus_check.McpClient(mcp_path, timeout=5.0)
    total_ok = 0
    total_errors = 0
    total_mutations = 0
    try:
        init = client.request("initialize", {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "blure-fuzz-parsers", "version": "1"},
        })
        if "error" in init or "result" not in init:
            raise FuzzFailure(f"initialize failed: {corpus_check.error_text(init) or init}")
        client.notify("notifications/initialized")

        with tempfile.TemporaryDirectory(prefix="blure-fuzz-") as tmpdir:
            for spec in valid_specs:
                name = spec["name"]
                with open(os.path.join(fixture_dir, name), "rb") as fh:
                    original = fh.read()
                mutated_path = os.path.join(tmpdir, name)
                steps = steps_for(spec, mutated_path)
                fixture_ok = 0
                fixture_errors = 0
                for i in range(args.iterations):
                    kind, mutated = mutate(rng, original, i)
                    with open(mutated_path, "wb") as fh:
                        fh.write(mutated)
                    outcome = "ok"
                    try:
                        for tool, arguments in steps:
                            resp = client.call_tool(tool, arguments)
                            step_outcome = validate_response(resp, tool)
                            if step_outcome != "ok":
                                outcome = step_outcome
                                break
                    except Exception as exc:
                        raise FuzzFailure(
                            f"{name} iteration {i} ({kind}, {len(mutated)} bytes) via {tool}: {exc}"
                        ) from exc
                    if not client.alive():
                        raise FuzzFailure(
                            f"server exited with code {client.proc.returncode} after "
                            f"{name} iteration {i} ({kind})"
                        )
                    if outcome == "ok":
                        fixture_ok += 1
                    else:
                        fixture_errors += 1
                total_ok += fixture_ok
                total_errors += fixture_errors
                total_mutations += args.iterations
                print(f"{name}: {args.iterations} mutations ({fixture_ok} ok, {fixture_errors} errors)")

        rc = client.shutdown()
        if rc is None:
            raise FuzzFailure("server did not exit after stdin EOF")
        if rc != 0:
            raise FuzzFailure(f"server exit code {rc}")
    except Exception as exc:
        print(f"FAIL fuzz: {exc}")
        if client.alive():
            client.kill()
        try:
            client.stderr.close()
        except OSError:
            pass
        return 1

    print(
        f"fuzz ok: {total_mutations} mutations across {len(valid_specs)} fixtures "
        f"({total_ok} ok, {total_errors} handled errors), seed {args.seed}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
