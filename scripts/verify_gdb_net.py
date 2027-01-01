#!/usr/bin/env python3
"""Headless verification for `blure-mcp --gdb-listen` GDB RSP network bridge.

Starts the server on loopback with a static image backend and drives a real TCP socket
through qSupported, halt reason, thread queries, register/memory read/write, breakpoints,
continue/step/vCont, bad checksum, and detach. Also checks non-loopback refusal, missing
backend exit handling, and clean shutdown.

Usage: python3 scripts/verify_gdb_net.py [dist-dir] [sample-binary]
"""
import json
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time


def rsp_encode(payload):
    body = bytearray()
    for b in payload.encode():
        if b in b"#$}*":
            body.append(ord("}"))
            body.append(b ^ 0x20)
        else:
            body.append(b)
    checksum = sum(body) & 0xFF
    return b"$" + bytes(body) + b"#" + f"{checksum:02x}".encode()


def rsp_decode(wire):
    if not (wire.startswith(b"$") and len(wire) >= 4 and wire[-3:-2] == b"#"):
        raise ValueError(f"bad frame {wire!r}")
    raw = wire[1:-3]
    out = bytearray()
    i = 0
    while i < len(raw):
        b = raw[i]
        if b == ord("}"):
            if i + 1 >= len(raw):
                raise ValueError("truncated escape")
            out.append(raw[i + 1] ^ 0x20)
            i += 2
        else:
            out.append(b)
            i += 1
    return out.decode("utf-8", "replace")


class RspClient:
    def __init__(self, sock):
        self.sock = sock
        self.buf = b""

    def send_raw(self, data):
        self.sock.sendall(data)

    def request(self, payload):
        self.send_raw(rsp_encode(payload))
        return self.read_reply()

    def read_reply(self):
        deadline = time.time() + 5.0
        while True:
            while self.buf[:1] in (b"+", b"-"):
                self.buf = self.buf[1:]
            if self.buf.startswith(b"$"):
                hash_at = self.buf.find(b"#", 1)
                if hash_at != -1 and len(self.buf) >= hash_at + 3:
                    wire = self.buf[: hash_at + 3]
                    self.buf = self.buf[hash_at + 3:]
                    return rsp_decode(wire)
            if time.time() > deadline:
                raise TimeoutError("timed out waiting for RSP reply")
            self.sock.settimeout(max(0.05, deadline - time.time()))
            chunk = self.sock.recv(4096)
            if not chunk:
                raise EOFError("connection closed while waiting for RSP reply")
            self.buf += chunk

    def read_nak(self):
        deadline = time.time() + 5.0
        while True:
            if self.buf.startswith(b"-"):
                self.buf = self.buf[1:]
                return True
            if self.buf.startswith(b"$"):
                return False
            if time.time() > deadline:
                raise TimeoutError("timed out waiting for RSP NAK")
            self.sock.settimeout(max(0.05, deadline - time.time()))
            chunk = self.sock.recv(4096)
            if not chunk:
                raise EOFError("connection closed while waiting for NAK")
            self.buf += chunk


def first_load_vaddr_offset(data):
    if len(data) < 64 or data[:4] != b"\x7fELF":
        return None
    if data[4] != 2 or data[5] != 1:
        return None
    phoff = struct.unpack_from("<Q", data, 32)[0]
    phentsize = struct.unpack_from("<H", data, 54)[0]
    phnum = struct.unpack_from("<H", data, 56)[0]
    best = None
    for i in range(phnum):
        off = phoff + i * phentsize
        if off + 56 > len(data):
            break
        p_type, _flags, p_offset, p_vaddr, _paddr, p_filesz, _memsz, _align = (
            struct.unpack_from("<IIQQQQQQ", data, off)
        )
        if p_type == 1 and p_filesz > 0:
            if best is None or p_vaddr < best[0]:
                best = (p_vaddr, p_offset)
    return best


def wait_for_port(log_path, proc):
    deadline = time.time() + 10.0
    while time.time() < deadline:
        if os.path.exists(log_path):
            text = open(log_path).read()
            m = re.search(r"gdb stub listening on 127\.0\.0\.1:(\d+)", text)
            if m:
                return int(m.group(1))
        if proc.poll() is not None:
            return None
        time.sleep(0.05)
    return None


def main():
    root = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    dist = sys.argv[1] if len(sys.argv) > 1 else os.path.join(root, "dist")
    target = sys.argv[2] if len(sys.argv) > 2 else "/bin/ls"
    mcp_bin = os.path.join(dist, "blure-mcp")
    for path in (mcp_bin, target):
        if not os.path.exists(path):
            print(f"skip: missing {path}", file=sys.stderr)
            return 2
    data = open(target, "rb").read()
    load = first_load_vaddr_offset(data)
    checks = {}
    tmp = tempfile.mkdtemp(prefix="gdb-net-ws534-")
    log_path = os.path.join(tmp, "server.log")
    log = open(log_path, "w")
    srv = subprocess.Popen(
        [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-core", target],
        stdout=log, stderr=log,
    )
    try:
        port = wait_for_port(log_path, srv)
        checks["server_started"] = port is not None
        if port is None:
            raise RuntimeError("server did not print listening port")

        sock = socket.create_connection(("127.0.0.1", port), timeout=5)
        client = RspClient(sock)

        qsup = client.request("qSupported:multiprocess+;swbreak+")
        checks["qsupported"] = (
            "PacketSize=4000" in qsup
            and "swbreak+" in qsup
            and "hwbreak-" in qsup
            and "vContSupported+" in qsup
        )
        checks["halt_reason"] = client.request("?").startswith("T05")
        checks["qattached"] = client.request("qAttached") == "1"
        checks["qc"] = client.request("qC") == "QC1"
        checks["qthreads"] = client.request("qfThreadInfo") == "m1"
        checks["g_empty"] = client.request("g") == ""
        checks["g_write"] = client.request("G01020304") == "OK"
        checks["g_read"] = client.request("g") == "01020304"

        if load is not None:
            addr, file_off = load
            expected = data[file_off:file_off + 4].hex()
            checks["memory_read"] = client.request(f"m{addr:x},4") == expected
        else:
            addr = 0
            checks["memory_read"] = True
        checks["memory_write"] = client.request(f"M{addr:x},2:4142") == "OK"
        checks["memory_write_read"] = client.request(f"m{addr:x},2") == "4142"
        checks["memory_oob"] = client.request("mffffffffffffffff,1") == "E01"

        bp = f"Z0,{addr:x},1"
        checks["breakpoint_set"] = client.request(bp) == "OK"
        checks["breakpoint_clear"] = client.request(f"z0,{addr:x},1") == "OK"
        checks["hw_unsupported"] = client.request(f"Z1,{addr:x},1") == ""
        checks["unsupported_empty"] = client.request("qOffsets") == ""

        checks["continue"] = client.request("c").startswith("T05")
        checks["step"] = client.request("s").startswith("T05")
        checks["vcont"] = client.request("vCont?") == "vCont;c;C;s;S"
        checks["vcont_cont"] = client.request("vCont;c").startswith("T05")

        client.send_raw(b"$qC#00")
        checks["bad_checksum_nak"] = client.read_nak()
        checks["alive_after_bad_checksum"] = client.request("qC") == "QC1"

        checks["detach"] = client.request("D") == "OK"
        sock.settimeout(2)
        try:
            closed = sock.recv(1) == b""
        except (socket.timeout, ConnectionResetError):
            closed = False
        checks["detach_closes_conn"] = closed
        sock.close()

        # Non-loopback bind is refused without the explicit opt-in.
        refused = subprocess.run(
            [mcp_bin, "--gdb-listen", "0.0.0.0:0", "--gdb-core", target],
            capture_output=True, text=True, timeout=10,
        )
        checks["remote_refused"] = (
            refused.returncode == 2 and "refusing non-loopback" in refused.stderr
        )

        missing = subprocess.run(
            [mcp_bin, "--gdb-listen", "127.0.0.1:0",
             "--gdb-core", "/nonexistent/ws534-missing-core"],
            capture_output=True, text=True, timeout=10,
        )
        checks["missing_backend_error"] = (
            missing.returncode == 2 and "cannot read" in missing.stderr
        )
        invalid = subprocess.run(
            [mcp_bin, "--gdb-listen", "not-an-address"],
            capture_output=True, text=True, timeout=10,
        )
        checks["invalid_listen_error"] = (
            invalid.returncode == 2 and "invalid --gdb-listen" in invalid.stderr
        )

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
