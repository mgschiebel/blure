#!/usr/bin/env python3
"""Headless verification for blure-mcp remote TLS/auth + blure-tui --connect.

Starts `blure-mcp --listen` with an auto-generated CA/leaf (TLS) and bearer token, verifies
/health, auth failures, /rpc/* and /mcp over HTTPS, then runs `blure-tui --connect` under a
PTY (no display) and checks remote sections/disassembly rendering and clean exit.

Usage: python3 scripts/verify_remote_pty.py [dist-dir] [sample-binary]
"""
import fcntl
import http.client
import json
import os
import pty
import select
import signal
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import termios
import time


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    p = s.getsockname()[1]
    s.close()
    return p


def https_req(ctx, port, method, path, body=None, headers=None):
    c = http.client.HTTPSConnection("localhost", port, context=ctx, timeout=10)
    h = {"Content-Type": "application/json"}
    if headers:
        h.update(headers)
    c.request(method, path, body=body, headers=h)
    r = c.getresponse()
    data = r.read().decode()
    hdrs = {k.lower(): v for k, v in r.getheaders()}
    status = r.status
    c.close()
    return status, hdrs, data


def main():
    root = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    dist = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "dist")
    target = sys.argv[2] if len(sys.argv) > 2 else "/bin/ls"
    mcp_bin = os.path.join(dist, "blure-mcp")
    tui_bin = os.path.join(dist, "blure-tui")
    for p in (mcp_bin, tui_bin, target):
        if not os.path.exists(p):
            print(f"skip: missing {p}", file=sys.stderr)
            return 2

    tmp = tempfile.mkdtemp(prefix="cutter-remote-")
    ca = os.path.join(tmp, "ca.pem")
    port = free_port()
    token = "test-token-remote"
    log_path = os.path.join(tmp, "server.log")
    log = open(log_path, "w")
    srv = subprocess.Popen(
        [mcp_bin, "--listen", f"127.0.0.1:{port}", "--token", token, "--tls-ca-out", ca],
        stdout=log, stderr=log,
    )
    checks = {}
    try:
        deadline = time.time() + 10
        while time.time() < deadline:
            txt = open(log_path).read() if os.path.exists(log_path) else ""
            if os.path.exists(ca) and "listening" in txt:
                break
            time.sleep(0.1)
        checks["server_started"] = "listening" in open(log_path).read()
        ctx = ssl.create_default_context(cafile=ca)

        st, _, body = https_req(ctx, port, "GET", "/health")
        checks["health_ok"] = st == 200 and "ok" in body

        st, _, _ = https_req(ctx, port, "POST", "/rpc/open", json.dumps({"path": target}))
        checks["rpc_requires_auth"] = st == 401

        st, _, body = https_req(ctx, port, "POST", "/rpc/open", json.dumps({"path": target}),
                                {"Authorization": "Bearer wrong"})
        checks["rpc_rejects_bad_token"] = st == 401

        auth = {"Authorization": f"Bearer {token}"}
        st, _, _ = https_req(ctx, port, "POST", "/rpc/data_xrefs", "{}")
        checks["data_xrefs_requires_auth"] = st == 401
        st, _, body = https_req(ctx, port, "POST", "/rpc/data_xrefs", "{}", auth)
        checks["data_xrefs_no_binary_404"] = (
            st == 404 and "no binary open" in body
        )
        st, _, _ = https_req(ctx, port, "POST", "/rpc/data_xrefs", "{bad", auth)
        checks["data_xrefs_malformed_json_400"] = st == 400
        st, _, body = https_req(ctx, port, "POST", "/rpc/data_xrefs",
                                json.dumps({"bogus": 1}), auth)
        checks["data_xrefs_unknown_field_400"] = (
            st == 400 and "invalid data xrefs request" in body
        )

        st, _, body = https_req(ctx, port, "POST", "/rpc/open", json.dumps({"path": target}), auth)
        snap = json.loads(body) if st == 200 else {}
        checks["rpc_open_ok"] = st == 200 and snap.get("info", {}).get("format") == "ELF64"

        st, _, body = https_req(ctx, port, "POST", "/rpc/snapshot", "{}", auth)
        checks["rpc_snapshot_ok"] = st == 200 and len(json.loads(body).get("sections", [])) > 5

        st, _, body = https_req(ctx, port, "POST", "/rpc/data_xrefs", "{}", auth)
        dx = json.loads(body) if st == 200 else {}
        dx_list = dx.get("xrefs", []) if isinstance(dx, dict) else []
        dx_shape_ok = (
            st == 200
            and dx.get("count") == len(dx_list)
            and all(all(k in x for k in ("from", "to", "kind", "insn_mnemonic"))
                    for x in dx_list)
        )
        checks["rpc_data_xrefs_ok"] = dx_shape_ok
        if dx_list:
            target_to = dx_list[0]["to"]
            st, _, body = https_req(ctx, port, "POST", "/rpc/data_xrefs",
                                    json.dumps({"addr": target_to}), auth)
            dx2 = json.loads(body) if st == 200 else {}
            dx2_list = dx2.get("xrefs", []) if isinstance(dx2, dict) else []
            checks["rpc_data_xrefs_filter_ok"] = (
                st == 200
                and dx2.get("count") == len(dx2_list)
                and len(dx2_list) >= 1
                and all(x.get("to") == target_to for x in dx2_list)
            )
        else:
            checks["rpc_data_xrefs_filter_ok"] = dx_shape_ok

        st, _, body = https_req(ctx, port, "POST", "/rpc/disassemble",
                                json.dumps({"addr": snap.get("info", {}).get("entry", 0), "count": 3}), auth)
        insns = json.loads(body).get("instructions", []) if st == 200 else []
        checks["rpc_disassemble_ok"] = st == 200 and len(insns) >= 2

        st, _, body = https_req(ctx, port, "POST", "/rpc/read",
                                json.dumps({"addr": snap.get("info", {}).get("entry", 0), "len": 16}), auth)
        checks["rpc_read_ok"] = st == 200 and len(json.loads(body).get("data", [])) == 16

        st, _, body = https_req(ctx, port, "POST", "/rpc/functions", "{}", auth)
        fns = json.loads(body).get("functions", []) if st == 200 else []
        checks["rpc_functions_ok"] = st == 200 and any(f.get("name") == "main" for f in fns)

        debug_paths = [
            "/rpc/debug/status", "/rpc/debug/launch", "/rpc/debug/attach",
            "/rpc/debug/detach", "/rpc/debug/kill", "/rpc/debug/continue",
            "/rpc/debug/step", "/rpc/debug/registers", "/rpc/debug/set_register",
            "/rpc/debug/read_memory", "/rpc/debug/write_memory",
            "/rpc/debug/set_breakpoint", "/rpc/debug/clear_breakpoint",
            "/rpc/debug/backtrace", "/rpc/debug/set_watchpoint",
            "/rpc/debug/clear_watchpoint", "/rpc/debug/list_watchpoints",
        ]
        debug_unauth_ok = True
        for path in debug_paths:
            st, _, _ = https_req(ctx, port, "POST", path, "{}")
            if st != 401:
                debug_unauth_ok = False
        checks["debug_rpc_requires_auth"] = debug_unauth_ok

        watch_paths = [
            ("/rpc/debug/set_watchpoint", {"addr": 4096, "len": 1, "access": "write"}, "set_watchpoint"),
            ("/rpc/debug/clear_watchpoint", {"slot": 0}, "clear_watchpoint"),
            ("/rpc/debug/list_watchpoints", {}, "list_watchpoints"),
        ]
        watch_bad_token_ok = True
        watch_no_session_ok = True
        watch_malformed_ok = True
        watch_unknown_ok = True
        watch_empty_ok = True
        for path, payload, label in watch_paths:
            st, _, _ = https_req(ctx, port, "POST", path, json.dumps(payload),
                                 {"Authorization": "Bearer wrong"})
            if st != 401:
                watch_bad_token_ok = False
            st, hdrs, body = https_req(ctx, port, "POST", path, json.dumps(payload), auth)
            parsed = json.loads(body) if body else {}
            if not (
                st == 404
                and hdrs.get("content-type", "").startswith("application/json")
                and "no live debug session" in parsed.get("message", "")
            ):
                watch_no_session_ok = False
            st, _, _ = https_req(ctx, port, "POST", path, "{bad", auth)
            if st != 400:
                watch_malformed_ok = False
            st, _, body = https_req(ctx, port, "POST", path,
                                    json.dumps({"bogus": 1}), auth)
            if not (st == 400 and f"invalid debug {label} request" in body):
                watch_unknown_ok = False
            st, _, _ = https_req(ctx, port, "POST", path, "", auth)
            if st != 400:
                watch_empty_ok = False
        checks["debug_watchpoint_rejects_bad_token"] = watch_bad_token_ok
        checks["debug_watchpoint_no_session_404"] = watch_no_session_ok
        checks["debug_watchpoint_malformed_json_400"] = watch_malformed_ok
        checks["debug_watchpoint_unknown_field_400"] = watch_unknown_ok
        checks["debug_watchpoint_empty_body_400"] = watch_empty_ok

        st, hdrs, body = https_req(ctx, port, "POST", "/rpc/debug/status", "{}", auth)
        no_session = json.loads(body) if body else {}
        checks["debug_status_no_session_404"] = (
            st == 404
            and hdrs.get("content-type", "").startswith("application/json")
            and "no live debug session" in no_session.get("message", "")
        )

        st, hdrs, body = https_req(ctx, port, "POST", "/rpc/debug/backtrace", "{}", auth)
        bt_no_session = json.loads(body) if body else {}
        checks["debug_backtrace_no_session_404"] = (
            st == 404
            and hdrs.get("content-type", "").startswith("application/json")
            and "no live debug session" in bt_no_session.get("message", "")
        )
        st, _, _ = https_req(ctx, port, "POST", "/rpc/debug/backtrace", "{bad", auth)
        checks["debug_backtrace_malformed_json_400"] = st == 400
        st, _, body = https_req(ctx, port, "POST", "/rpc/debug/backtrace",
                                json.dumps({"bogus": 1}), auth)
        checks["debug_backtrace_unknown_field_400"] = (
            st == 400 and "invalid debug backtrace request" in body
        )

        st, _, _ = https_req(ctx, port, "POST", "/rpc/debug/launch", "{bad", auth)
        checks["debug_malformed_json_400"] = st == 400

        st, _, body = https_req(ctx, port, "POST", "/rpc/debug/launch",
                                json.dumps({"path": "/bin/true", "bogus": 1}), auth)
        checks["debug_unknown_field_400"] = (
            st == 400 and "invalid debug launch request" in body
        )

        st, _, _ = https_req(ctx, port, "POST", "/rpc/debug/status",
                             json.dumps({"bogus": 1}), auth)
        checks["debug_empty_request_unknown_field_400"] = st == 400
        st, _, body = https_req(ctx, port, "POST", "/rpc/debug/status", "{}", auth)
        checks["debug_server_alive_after_bad_requests"] = (
            st == 404 and "no live debug session" in body
        )

        st, _, body = https_req(ctx, port, "POST", "/rpc/debug/launch",
                                json.dumps({"path": "/bin/true"}), auth)
        launched = json.loads(body) if st == 200 else {}
        live_launch_ok = st == 200 and launched.get("pid", 0) > 0
        if live_launch_ok:
            pid = launched["pid"]
            checks["debug_launch_ok"] = True
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/status", "{}", auth)
            dbg_status = json.loads(body) if st == 200 else {}
            checks["debug_status_ok"] = (
                st == 200 and dbg_status.get("pid") == pid
                and dbg_status.get("stopped") is True
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/registers", "{}", auth)
            regs = json.loads(body) if st == 200 else {}
            checks["debug_registers_ok"] = (
                st == 200 and regs.get("rip", 0) != 0
                and "rax" in regs and "rsp" in regs
            )

            wp_addr = regs.get("rsp", 0) & ~7
            wp_body = {"addr": wp_addr, "len": 8, "access": "write"}
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps(wp_body), auth)
            wp = json.loads(body) if st == 200 else {}
            checks["debug_watchpoint_set_ok"] = (
                st == 200 and wp.get("slot") == 0 and wp.get("addr") == wp_addr
                and wp.get("len") == 8 and wp.get("access") == "write"
                and wp.get("added") is True and wp.get("count") == 1
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/list_watchpoints",
                                    "{}", auth)
            wp_list = json.loads(body) if st == 200 else {}
            wp_items = wp_list.get("watchpoints", []) if isinstance(wp_list, dict) else []
            checks["debug_watchpoint_list_ok"] = (
                st == 200 and wp_list.get("count") == 1 and len(wp_items) == 1
                and wp_items[0].get("slot") == 0
                and wp_items[0].get("addr") == wp_addr
                and wp_items[0].get("len") == 8
                and wp_items[0].get("access") == "write"
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps({"addr": wp_addr + 1, "len": 4, "access": "write"}), auth)
            checks["debug_watchpoint_alignment_400"] = (
                st == 400 and "not aligned" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps({"addr": wp_addr, "len": 3, "access": "write"}), auth)
            checks["debug_watchpoint_len_400"] = (
                st == 400 and "len must be" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps({"addr": wp_addr, "len": 1, "access": "read"}), auth)
            checks["debug_watchpoint_access_400"] = (
                st == 400 and "access must be" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps({"len": 8}), auth)
            checks["debug_watchpoint_missing_addr_400"] = (
                st == 400 and "invalid debug set_watchpoint request" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps(wp_body), auth)
            checks["debug_watchpoint_duplicate_409"] = (
                st == 409 and "already occupies" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/clear_watchpoint",
                                    json.dumps({"addr": wp_addr}), auth)
            wp_clear = json.loads(body) if st == 200 else {}
            checks["debug_watchpoint_clear_addr_ok"] = (
                st == 200 and wp_clear.get("slot") == 0
                and wp_clear.get("addr") == wp_addr
                and wp_clear.get("removed") is True
                and wp_clear.get("count") == 0
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/list_watchpoints",
                                    "{}", auth)
            wp_after = json.loads(body) if st == 200 else {}
            checks["debug_watchpoint_list_empty_ok"] = (
                st == 200 and wp_after.get("count") == 0
                and wp_after.get("watchpoints") == []
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/clear_watchpoint",
                                    json.dumps({}), auth)
            checks["debug_watchpoint_clear_bad_request_400"] = (
                st == 400 and "exactly one" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/clear_watchpoint",
                                    json.dumps({"slot": 0, "addr": wp_addr}), auth)
            checks["debug_watchpoint_clear_both_400"] = (
                st == 400 and "exactly one" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/set_watchpoint",
                                    json.dumps(wp_body), auth)
            wp2 = json.loads(body) if st == 200 else {}
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/clear_watchpoint",
                                    json.dumps({"slot": wp2.get("slot", 0)}), auth)
            wp_clear_slot = json.loads(body) if st == 200 else {}
            checks["debug_watchpoint_clear_slot_ok"] = (
                st == 200 and wp_clear_slot.get("removed") is True
                and wp_clear_slot.get("count") == 0
            )

            bt_reg_names = [
                "rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "rsp",
                "r8", "r9", "r10", "r11", "r12", "r13", "r14", "r15", "rip",
            ]
            bt_req = {
                "pc": regs.get("rip", 0),
                "regs": [{"name": n, "value": regs.get(n, 0)} for n in bt_reg_names],
                "max_frames": 8,
            }
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/backtrace",
                                    json.dumps(bt_req), auth)
            bt = json.loads(body) if st == 200 else {}
            checks["debug_backtrace_ok"] = (
                st == 200
                and isinstance(bt.get("frames"), list)
                and isinstance(bt.get("stop"), str)
                and isinstance(bt.get("truncated"), bool)
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/backtrace",
                                    json.dumps({"regs": [{"name": "bogus", "value": 1}]}), auth)
            checks["debug_backtrace_unknown_reg_400"] = (
                st == 400 and "unknown x86-64 register: bogus" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/read_memory",
                                    json.dumps({"addr": 0, "len": 0}), auth)
            checks["debug_bounds_400"] = st == 400 and "len must be between" in body
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/attach",
                                    json.dumps({"pid": 999999}), auth)
            checks["debug_attach_already_active_400"] = (
                st == 400 and "already active" in body
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/detach", "{}", auth)
            detached = json.loads(body) if st == 200 else {}
            checks["debug_detach_ok"] = (
                st == 200 and detached.get("pid") == pid
                and bool(detached.get("detached") or detached.get("killed"))
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/status", "{}", auth)
            checks["debug_status_after_detach_404"] = (
                st == 404 and "no live debug session" in body
            )
        else:
            # ptrace denied (sandbox): expect a clean JSON error and no live session left.
            launch_err = json.loads(body) if body else {}
            checks["debug_launch_denied_clean"] = (
                st in (400, 500)
                and "launch failed" in launch_err.get("message", "")
            )
            st, _, body = https_req(ctx, port, "POST", "/rpc/debug/status", "{}", auth)
            checks["debug_status_after_failed_launch_404"] = (
                st == 404 and "no live debug session" in body
            )

        init_msg = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
                    "params": {"protocolVersion": "2025-11-25", "capabilities": {},
                               "clientInfo": {"name": "verify", "version": "1"}}}
        st, hdrs, body = https_req(ctx, port, "POST", "/mcp", json.dumps(init_msg), auth)
        sid = hdrs.get("mcp-session-id", "")
        checks["mcp_initialize_ok"] = (st == 200 and "serverInfo" in body and bool(sid)
                                       and hdrs.get("content-type", "").startswith("application/json"))

        st, _, _ = https_req(ctx, port, "POST", "/mcp",
                             json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                             {**auth, "Mcp-Session-Id": sid})
        checks["mcp_initialized_ok"] = st == 202

        call = {"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                "params": {"name": "open", "arguments": {"path": target}}}
        st, _, body = https_req(ctx, port, "POST", "/mcp", json.dumps(call),
                                {**auth, "Mcp-Session-Id": sid})
        checks["mcp_tools_call_ok"] = st == 200 and "ELF64" in body

        # SSE POST /mcp: initialize, state persistence, isolation, auth and errors.
        sse_auth = {**auth, "Accept": "text/event-stream"}
        st, hdrs, body = https_req(ctx, port, "POST", "/mcp", json.dumps(init_msg), sse_auth)
        sse_sid = hdrs.get("mcp-session-id", "")
        checks["mcp_sse_initialize_ok"] = (
            st == 200
            and hdrs.get("content-type", "").startswith("text/event-stream")
            and "no-cache" in hdrs.get("cache-control", "")
            and "event: message" in body
            and "data: {" in body
            and "serverInfo" in body
            and bool(sse_sid)
        )
        sse_headers = {**auth, "Mcp-Session-Id": sse_sid, "Accept": "text/event-stream"}
        st, _, _ = https_req(ctx, port, "POST", "/mcp",
                             json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                             sse_headers)
        checks["mcp_sse_initialized_ok"] = st == 202

        st, hdrs, body = https_req(ctx, port, "POST", "/mcp", json.dumps(call), sse_headers)
        checks["mcp_sse_open_ok"] = (
            st == 200
            and hdrs.get("content-type", "").startswith("text/event-stream")
            and "event: message" in body
            and "ELF64" in body
        )

        info_call = {"jsonrpc": "2.0", "id": 11, "method": "tools/call",
                     "params": {"name": "info", "arguments": {}}}
        st, hdrs, body = https_req(ctx, port, "POST", "/mcp", json.dumps(info_call), sse_headers)
        checks["mcp_sse_state_persists"] = (
            st == 200
            and hdrs.get("content-type", "").startswith("text/event-stream")
            and "event: message" in body
            and "ELF64" in body
        )

        # Another initialized session must not see the first session's open binary.
        st, hdrs, body = https_req(ctx, port, "POST", "/mcp", json.dumps(init_msg), sse_auth)
        other_sid = hdrs.get("mcp-session-id", "")
        other_headers = {**auth, "Mcp-Session-Id": other_sid, "Accept": "text/event-stream"}
        https_req(ctx, port, "POST", "/mcp",
                  json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
                  other_headers)
        st, _, body = https_req(ctx, port, "POST", "/mcp", json.dumps(info_call), other_headers)
        checks["mcp_sse_session_isolated"] = (
            st == 200 and "event: message" in body
            and "no binary open" in body and "ELF64" not in body
        )

        st, _, _ = https_req(ctx, port, "POST", "/mcp", json.dumps(init_msg),
                             {"Accept": "text/event-stream"})
        checks["mcp_sse_requires_auth"] = st == 401

        st, _, _ = https_req(ctx, port, "POST", "/mcp", json.dumps(call),
                             {**auth, "Mcp-Session-Id": "unknown-session"})
        checks["mcp_unknown_session_404"] = st == 404

        st, hdrs, _ = https_req(ctx, port, "GET", "/mcp", None, auth)
        checks["mcp_get_not_allowed"] = st == 405 and hdrs.get("allow", "").upper() == "POST"

        # Remote TUI under a PTY (headless; no display).
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 40, 120, 0, 0))
        env = dict(os.environ)
        env["TERM"] = "xterm-256color"
        env["LANG"] = "C.UTF-8"
        tui = subprocess.Popen(
            [tui_bin, "--connect", f"https://localhost:{port}", "--token", token, "--ca", ca, target],
            stdin=slave, stdout=slave, stderr=slave, env=env, start_new_session=True, close_fds=True,
        )
        os.close(slave)
        out = bytearray()

        def pump(sec):
            end = time.time() + sec
            while time.time() < end:
                r, _, _ = select.select([master], [], [], 0.05)
                if r:
                    try:
                        chunk = os.read(master, 65536)
                    except OSError:
                        return
                    if not chunk:
                        return
                    out.extend(chunk)

        pump(1.2)
        initial = bytes(out).decode("utf-8", errors="replace")
        checks["tui_remote_initial"] = "ELF64" in initial and "[Sections]" in initial and ".note.gnu.build-id" in initial
        os.write(master, b"6")
        pump(0.6)
        dis = bytes(out).decode("utf-8", errors="replace")
        checks["tui_remote_disasm"] = "Disassembly" in dis and "endbr64" in dis
        os.write(master, b"2")
        pump(0.5)
        fnscreen = bytes(out).decode("utf-8", errors="replace")
        checks["tui_remote_functions"] = "main" in fnscreen

        # Remote :dbg status and Debug pane render gracefully (no session is fine).
        mark = len(out)
        os.write(master, b":")
        pump(0.2)
        os.write(master, b"dbg status")
        pump(0.2)
        os.write(master, b"\n")
        pump(0.8)
        dbg_text = bytes(out[mark:]).decode("utf-8", errors="replace")
        checks["tui_remote_dbg_status"] = (
            "remote debug" in dbg_text and "no live debug session" in dbg_text
        )
        mark = len(out)
        os.write(master, b"d")
        pump(0.5)
        dbg_pane = bytes(out[mark:]).decode("utf-8", errors="replace")
        checks["tui_remote_dbg_pane"] = (
            "[Debug]" in dbg_pane and "Debug (remote)" in dbg_pane
        )

        # Remote :dbg bt and data xrefs no longer show local-only notices.
        mark = len(out)
        os.write(master, b":")
        pump(0.2)
        os.write(master, b"dbg bt")
        pump(0.2)
        os.write(master, b"\n")
        pump(0.8)
        bt_text = bytes(out[mark:]).decode("utf-8", errors="replace")
        checks["tui_remote_dbg_bt"] = (
            "remote debug" in bt_text
            and "no live debug session" in bt_text
            and "unavailable" not in bt_text
        )

        # Remote watchpoint RPCs: unavailable session status, then TUI set/list/clear commands
        # against a live daemon debug session when ptrace is available.
        mark = len(out)
        os.write(master, b":")
        pump(0.2)
        os.write(master, b"dbg watches")
        pump(0.2)
        os.write(master, b"\n")
        pump(0.8)
        watch_err_text = bytes(out[mark:]).decode("utf-8", errors="replace")
        checks["tui_remote_dbg_watch_no_session"] = (
            "remote debug" in watch_err_text
            and "404" in watch_err_text
            and "no live debug session" in watch_err_text
        )
        if live_launch_ok:
            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg launch /bin/true")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_launch_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_launch"] = "launched pid" in watch_launch_text

            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg watch 0x1000 8 w")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_set_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_set"] = (
                "watchpoint set slot 0" in watch_set_text
                and "0x1000" in watch_set_text
            )

            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg watches")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_list_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_list"] = (
                "watchpoints: 1" in watch_list_text
                and "slot 0" in watch_list_text
                and "0x1000" in watch_list_text
            )

            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg watch-clear 0")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_clear_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_clear"] = (
                "watchpoint cleared from slot 0" in watch_clear_text
            )

            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg watches")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_empty_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_empty"] = "watchpoints: 0" in watch_empty_text

            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg detach")
            pump(0.2)
            os.write(master, b"\n")
            pump(1.0)
            watch_detach_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_detach"] = (
                "detached pid" in watch_detach_text
                or "killed pid" in watch_detach_text
            )
        else:
            mark = len(out)
            os.write(master, b":")
            pump(0.2)
            os.write(master, b"dbg watch 0x1000 8 w")
            pump(0.2)
            os.write(master, b"\n")
            pump(0.8)
            watch_unavail_text = bytes(out[mark:]).decode("utf-8", errors="replace")
            checks["tui_remote_dbg_watch_unavailable"] = (
                "remote debug" in watch_unavail_text
                and "no live debug session" in watch_unavail_text
            )

        mark = len(out)
        os.write(master, b":")
        pump(0.2)
        os.write(master, b"dataxrefs")
        pump(0.2)
        os.write(master, b"\n")
        pump(0.8)
        dx_text = bytes(out[mark:]).decode("utf-8", errors="replace")
        checks["tui_remote_data_xrefs"] = (
            "Xrefs data" in dx_text and "local mode only" not in dx_text
        )
        os.write(master, b"q")
        pump(0.5)
        try:
            rc = tui.wait(timeout=3)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(tui.pid), signal.SIGTERM)
            rc = None
        os.close(master)
        checks["tui_remote_clean_exit"] = rc == 0

        # Auth error path on TUI: wrong token should show an error and exit on q.
        master, slave = pty.openpty()
        fcntl.ioctl(slave, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 80, 0, 0))
        tui2 = subprocess.Popen(
            [tui_bin, "--connect", f"https://localhost:{port}", "--token", "wrong", "--ca", ca, target],
            stdin=slave, stdout=slave, stderr=slave, env=env, start_new_session=True, close_fds=True,
        )
        os.close(slave)
        out2 = bytearray()
        end = time.time() + 1.2
        while time.time() < end:
            r, _, _ = select.select([master], [], [], 0.05)
            if r:
                try:
                    chunk = os.read(master, 65536)
                except OSError:
                    break
                if chunk:
                    out2.extend(chunk)
        os.write(master, b"q")
        time.sleep(0.2)
        try:
            tui2.wait(timeout=2)
        except subprocess.TimeoutExpired:
            os.killpg(os.getpgid(tui2.pid), signal.SIGTERM)
        os.close(master)
        checks["tui_remote_auth_error"] = b"unauthorized" in bytes(out2) or b"server returned 401" in bytes(out2)

        ok = all(checks.values())
        print(json.dumps({"ok": ok, "port": port, "checks": checks}, indent=2))
        return 0 if ok else 1
    finally:
        srv.terminate()
        try:
            srv.wait(timeout=2)
        except Exception:
            srv.kill()
        log.close()


if __name__ == "__main__":
    sys.exit(main())
