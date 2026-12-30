#!/usr/bin/env python3
"""Deterministic malformed-argument smoke for blure-mcp.

Fetches the tool catalog with tools/list, then sends a bounded, deterministic
set of malformed tools/call arguments to every tool: missing/null/empty or
non-object arguments, unknown fields, wrong types, huge strings/integers/
floats/arrays, out-of-range numbers, safe nonexistent/traversal/empty paths,
and bad hex/expressions. Tools that could launch a process or read a file are
only sent clearly invalid arguments (live_debug_launch never gets a string
path), so rejected calls have no side effects.

Checks every response is valid JSON-RPC with the matching id (tool error or
JSON-RPC error are both fine), that the server stays alive with no stderr,
that read-only session state and tools/list are unchanged afterward, and that
opening a valid sample binary still works.

Usage: python3 tests/fuzz_mcp_args.py [--mcp PATH] [--tools PATTERN]

Default mcp binary is dist/blure-mcp. PATTERN matches tool names by glob
(fnmatch) or, without wildcards, exact name or substring.
"""
import argparse
import fnmatch
import json
import os
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import corpus_check  # noqa: E402

HUGE_STRING = "A" * 9000
HUGE_ARRAY = ["x" * 64] * 256
HUGE_INT = 10 ** 100
BAD_HEX = "zz 00 not-hex"
INVALID_SOURCE = "struct {"
INVALID_ASM = "not an instruction"
INVALID_ESIL = "not_an_esil_op"
INVALID_FLIRT = "not a valid flirt pattern"
SAFE_PATHS = (
    "",
    "/nonexistent/ws318/../blure-mcp-missing.bin",
    "../../../../../../nonexistent-ws318/blure-mcp-missing.bin",
)
STATE_TOOLS = (
    "get_config",
    "list_types",
    "list_comments",
    "list_flags",
    "list_bookmarks",
    "debug_status",
    "live_debug_status",
)


class ArgFuzzFailure(Exception):
    pass


def require(condition, message):
    if not condition:
        raise ArgFuzzFailure(message)


def tool_matches(pattern, name):
    if pattern is None:
        return True
    if any(ch in pattern for ch in "*?["):
        return fnmatch.fnmatchcase(name, pattern)
    return name == pattern or pattern in name


def fetch_tools(client):
    resp = client.request("tools/list", {})
    require("error" not in resp, f"tools/list JSON-RPC error: {corpus_check.error_text(resp)}")
    result = resp.get("result")
    require(isinstance(result, dict), "tools/list: missing result object")
    tools = result.get("tools")
    require(isinstance(tools, list) and tools, "tools/list: missing tools array")
    seen = set()
    out = []
    for tool in tools:
        require(isinstance(tool, dict) and isinstance(tool.get("name"), str),
                f"tools/list: malformed tool entry {tool!r}")
        name = tool["name"]
        require(name not in seen, f"tools/list: duplicate tool name {name!r}")
        require(isinstance(tool.get("inputSchema"), dict),
                f"tools/list: {name} missing inputSchema object")
        seen.add(name)
        out.append(tool)
    out.sort(key=lambda t: t["name"])
    return out


def schema_properties(schema):
    props = schema.get("properties")
    return props if isinstance(props, dict) else {}


def placeholder_value(prop):
    ptype = prop.get("type") if isinstance(prop, dict) else None
    if ptype == "string":
        return "x"
    if ptype == "integer":
        return 0
    if ptype == "boolean":
        return False
    if ptype == "array":
        return []
    if ptype == "object":
        return {}
    return None


def required_placeholders(schema):
    props = schema_properties(schema)
    required = schema.get("required")
    if not isinstance(required, list):
        return {}
    return {
        name: placeholder_value(props.get(name, {}))
        for name in required
        if name in props
    }


def wrong_type_value(ptype):
    if ptype == "string":
        return 12345
    if ptype == "integer":
        return "not-an-integer"
    if ptype == "boolean":
        return "not-a-boolean"
    if ptype == "array":
        return "not-an-array"
    if ptype == "object":
        return ["not-an-object"]
    return {"unexpected": True}


def integer_edge(prop, index):
    maximum = prop.get("maximum")
    minimum = prop.get("minimum")
    max_plus = maximum + 1 if isinstance(maximum, int) else 2 ** 64
    min_minus = minimum - 1 if isinstance(minimum, int) and minimum > 0 else 0
    choices = (-1, max_plus, min_minus, 0, HUGE_INT, 1.5)
    return choices[index % len(choices)]


def string_edge(tool, prop_name, index):
    if prop_name == "path":
        return SAFE_PATHS[index % len(SAFE_PATHS)]
    if prop_name in ("hex", "pattern") or tool in ("search_bytes", "search_signature", "dwarf_expr_eval"):
        return BAD_HEX
    if tool == "parse_type" or prop_name == "source":
        return INVALID_SOURCE
    if tool == "assemble":
        return INVALID_ASM
    if tool == "eval_esil" or prop_name == "expr":
        return INVALID_ESIL
    if tool == "search_flirt" or prop_name == "patterns":
        return INVALID_FLIRT
    return HUGE_STRING


def build_cases(tool_name, schema, index):
    """Returns deterministic (label, params) pairs for one tool."""
    props = schema_properties(schema)
    names = list(props)
    cases = [
        ("missing-arguments", {"name": tool_name}),
        ("null-arguments", {"name": tool_name, "arguments": None}),
        ("empty-object", {"name": tool_name, "arguments": {}}),
        ("unknown-field", {
            "name": tool_name,
            "arguments": {"__ws318_unknown__": {"nested": [1, 2, 3]}},
        }),
    ]

    if names:
        first = names[0]
        first_type = props[first].get("type") if isinstance(props[first], dict) else None
        cases.append((
            f"wrong-type:{first}",
            {"name": tool_name, "arguments": {first: wrong_type_value(first_type)}},
        ))
    else:
        cases.append((
            "wrong-type:arguments-list",
            {"name": tool_name, "arguments": [1, 2, 3]},
        ))

    if tool_name == "live_debug_launch":
        # Never send a string path: launch would try to spawn a process.
        cases.append((
            "edge:argv-huge-array",
            {"name": tool_name, "arguments": {"argv": HUGE_ARRAY}},
        ))
        cases.append((
            "wrong-type:argv",
            {"name": tool_name, "arguments": {"path": 12345, "argv": "not-an-array"}},
        ))
        return cases

    if names:
        first = names[0]
        prop = props[first] if isinstance(props[first], dict) else {}
        ptype = prop.get("type")
        if ptype == "string":
            value = string_edge(tool_name, first, index)
        elif ptype == "integer":
            value = integer_edge(prop, index)
        elif ptype == "boolean":
            value = 1
        elif ptype == "array":
            value = [1, 2, 3]
        elif ptype == "object":
            value = {"unexpected": [1, 2, 3]}
        else:
            value = HUGE_STRING
        cases.append((f"edge:{first}", {"name": tool_name, "arguments": {first: value}}))
    else:
        cases.append((
            "edge:arguments-string",
            {"name": tool_name, "arguments": HUGE_STRING},
        ))

    if "path" in props:
        args = required_placeholders(schema)
        args["path"] = SAFE_PATHS[(index + 1) % len(SAFE_PATHS)]
        cases.append(("edge:path-alt", {"name": tool_name, "arguments": args}))

    for name in names:
        if name == "hex" or (tool_name == "search_signature" and name == "pattern"):
            if names[0] != name:
                args = required_placeholders(schema)
                args[name] = BAD_HEX
                cases.append((f"bad-hex:{name}", {"name": tool_name, "arguments": args}))
            break

    for name in names[1:]:
        prop = props[name] if isinstance(props[name], dict) else {}
        ptype = prop.get("type")
        if ptype in ("boolean", "array"):
            args = required_placeholders(schema)
            args[name] = wrong_type_value(ptype)
            cases.append((
                f"wrong-type:{name}",
                {"name": tool_name, "arguments": args},
            ))
    return cases


def send_tool_call(client, params):
    resp = client.request("tools/call", params)
    rid = client.next_id
    require(isinstance(resp, dict), "response is not a JSON object")
    require(resp.get("jsonrpc") == "2.0", f"bad jsonrpc version: {resp.get('jsonrpc')!r}")
    require(resp.get("id") == rid, f"response id {resp.get('id')!r} != {rid}")
    if "error" in resp:
        err = resp["error"]
        require(isinstance(err, dict), "JSON-RPC error is not an object")
        require(isinstance(err.get("code"), int) and isinstance(err.get("message"), str),
                f"malformed JSON-RPC error: {err!r}")
        return "error"
    require("result" in resp, "response has neither result nor error")
    result = resp["result"]
    require(isinstance(result, dict), "tool result is not an object")
    require(isinstance(result.get("content"), list), "tool result missing content array")
    if result.get("isError"):
        return "tool_error"
    return "ok"


def check_invalid_surrogate(client):
    raw = (
        b'{"jsonrpc":"2.0","id":999999,"method":"tools/call",'
        b'"params":{"name":"demangle","arguments":{"name":"\\ud800"}}}\n'
    )
    client.proc.stdin.write(raw)
    client.proc.stdin.flush()
    line = client._read_line(client.timeout)
    resp = json.loads(line.decode("utf-8"))
    require(isinstance(resp, dict), "surrogate response is not a JSON object")
    require(resp.get("jsonrpc") == "2.0", "surrogate response bad jsonrpc version")
    require("error" in resp and "result" not in resp,
            f"surrogate response expected JSON-RPC error: {resp!r}")
    err = resp["error"]
    require(isinstance(err, dict) and isinstance(err.get("code"), int)
            and isinstance(err.get("message"), str),
            f"surrogate response malformed error: {err!r}")


def response_signature(resp):
    if "error" in resp:
        return json.dumps({"error": resp["error"]}, sort_keys=True)
    return json.dumps({"result": resp.get("result")}, sort_keys=True)


def snapshot_state(client):
    snap = {}
    for tool in STATE_TOOLS:
        resp = client.call_tool(tool, {})
        require(isinstance(resp, dict) and ("result" in resp or "error" in resp),
                f"state snapshot {tool}: malformed response")
        snap[tool] = response_signature(resp)
    return snap


def find_open_fixture(root):
    candidates = [
        "/bin/ls",
        "/usr/bin/ls",
        "/usr/bin/env",
        os.path.join(root, "tests", "generated_corpus", "elf64_valid.bin"),
        "/tmp/blure-corpus/elf64_valid.bin",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mcp", default=os.path.join("dist", "blure-mcp"),
                        help="path to blure-mcp binary (default: dist/blure-mcp)")
    parser.add_argument("--tools", default=None,
                        help="only test tools matching this glob or substring")
    args = parser.parse_args()

    mcp_path = args.mcp if os.path.isabs(args.mcp) else os.path.join(root, args.mcp)
    if not os.path.isfile(mcp_path):
        print(f"error: blure-mcp binary not found: {mcp_path}", file=sys.stderr)
        return 2

    client = corpus_check.McpClient(mcp_path, timeout=5.0)
    try:
        init = client.request("initialize", {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "blure-fuzz-mcp-args", "version": "1"},
        })
        if "error" in init or "result" not in init:
            raise ArgFuzzFailure(
                f"initialize failed: {corpus_check.error_text(init) or init}"
            )
        client.notify("notifications/initialized")
        tools = fetch_tools(client)
        selected_names = {tool["name"] for tool in tools if tool_matches(args.tools, tool["name"])}
        if not selected_names:
            raise ArgFuzzFailure(f"--tools pattern matched no tools: {args.tools!r}")

        check_invalid_surrogate(client)
        require(client.alive(), "server exited after surrogate request")

        state_before = snapshot_state(client)
        calls_sent = 0
        errors_handled = 0
        accepted = 0
        for index, tool in enumerate(tools):
            tool_name = tool["name"]
            if tool_name not in selected_names:
                continue
            for label, params in build_cases(tool_name, tool["inputSchema"], index):
                try:
                    outcome = send_tool_call(client, params)
                except Exception as exc:
                    raise ArgFuzzFailure(f"{tool_name} [{label}]: {exc}") from exc
                if not client.alive():
                    raise ArgFuzzFailure(
                        f"server exited with code {client.proc.returncode} "
                        f"after {tool_name} [{label}]"
                    )
                calls_sent += 1
                if outcome == "ok":
                    accepted += 1
                else:
                    errors_handled += 1
        require(client.alive(), "server exited during malformed argument batch")

        state_after = snapshot_state(client)
        changed = [tool for tool in STATE_TOOLS if state_before[tool] != state_after[tool]]
        require(not changed,
                f"session state changed after rejected calls: {', '.join(changed)}")

        tools_after = fetch_tools(client)
        before_names = [tool["name"] for tool in tools]
        after_names = [tool["name"] for tool in tools_after]
        require(len(after_names) == len(before_names),
                f"tools/list count changed: {len(before_names)} -> {len(after_names)}")
        require(after_names == before_names, "tools/list contents changed after malformed calls")

        fixture = find_open_fixture(root)
        require(fixture is not None,
                "no valid fixture found for open check (/bin/ls or generated corpus)")
        open_resp = client.call_tool("open", {"path": fixture})
        require("error" not in open_resp,
                f"open {fixture} JSON-RPC error: {corpus_check.error_text(open_resp)}")
        open_data = corpus_check.structured_content(open_resp)
        require(isinstance(open_data, dict) and isinstance(open_data.get("format"), str)
                and open_data["format"] != "",
                f"open {fixture} failed after malformed batch: {open_resp!r}")
        require(client.alive(), "server exited during post-check")

        rc = client.shutdown()
        if rc is None:
            raise ArgFuzzFailure("server did not exit after stdin EOF")
        if rc != 0:
            raise ArgFuzzFailure(f"server exit code {rc}")
        stderr_text = client.stderr_text().strip()
        if stderr_text:
            raise ArgFuzzFailure(f"unexpected stderr: {stderr_text.splitlines()[-1]}")
    except Exception as exc:
        print(f"FAIL fuzz_mcp_args: {exc}")
        if client.alive():
            client.kill()
        try:
            client.stderr.close()
        except OSError:
            pass
        return 1
    finally:
        if client.alive():
            client.kill()
        try:
            client.stderr.close()
        except OSError:
            pass

    print(
        f"fuzz_mcp_args ok: {len(selected_names)} tools, {calls_sent} calls sent, "
        f"{errors_handled} errors handled, {accepted} accepted, surrogate rejected, "
        f"alive, state unchanged, tools/list count {len(before_names)}, "
        f"open {fixture} ok ({open_data['format']})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
