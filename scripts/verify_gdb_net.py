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

        def reg_q(buf, off):
            return struct.unpack_from("<Q", buf, off)[0]

        # Live backend: launch the target stopped at exec entry.
        live_log_path = os.path.join(tmp, "live.log")
        live_log = open(live_log_path, "w")
        live_srv = None
        live_sock = None
        live_pid = None
        try:
            live_srv = subprocess.Popen(
                [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-live", target],
                stdout=live_log, stderr=live_log,
            )
            live_port = wait_for_port(live_log_path, live_srv)
            checks["live_server_started"] = live_port is not None
            if live_port is None:
                raise RuntimeError("live server did not print listening port")
            live_sock = socket.create_connection(("127.0.0.1", live_port), timeout=5)
            client = RspClient(live_sock)

            lqsup = client.request("qSupported:multiprocess+;swbreak+")
            checks["live_qsupported"] = (
                "PacketSize=4000" in lqsup
                and "swbreak+" in lqsup
                and "hwbreak-" in lqsup
                and "vContSupported+" in lqsup
            )
            checks["live_halt_reason"] = client.request("?").startswith("T05")
            checks["live_qattached"] = client.request("qAttached") == "0"
            qc = client.request("qC")
            checks["live_qc"] = qc.startswith("QC") and len(qc) > 2
            tid_hex = qc[2:] if qc.startswith("QC") else ""
            try:
                live_pid = int(tid_hex, 16)
            except ValueError:
                live_pid = None
            checks["live_qthreads"] = client.request("qfThreadInfo") == "m" + tid_hex

            regs_hex = client.request("g")
            checks["live_g_read"] = len(regs_hex) == 384
            orig_regs = bytes.fromhex(regs_hex) if len(regs_hex) == 384 else b""
            rip0 = reg_q(orig_regs, 128) if len(orig_regs) == 192 else 0
            rsp0 = reg_q(orig_regs, 56) if len(orig_regs) == 192 else 0
            checks["live_regs_sane"] = rip0 != 0 and rsp0 != 0

            mem = client.request(f"m{rip0:x},4")
            checks["live_memory_read"] = len(mem) == 8
            scratch_addr = (rsp0 - 0x100) & ~0xF
            orig_scratch = client.request(f"m{scratch_addr:x},2")
            checks["live_scratch_read"] = len(orig_scratch) == 4
            checks["live_memory_write"] = (
                client.request(f"M{scratch_addr:x},2:4142") == "OK"
            )
            checks["live_memory_write_read"] = (
                client.request(f"m{scratch_addr:x},2") == "4142"
            )
            checks["live_memory_restore"] = (
                client.request(f"M{scratch_addr:x},2:{orig_scratch}") == "OK"
            )
            checks["live_memory_oob"] = (
                client.request("mffffffffffffffff,1") == "E01"
            )
            checks["live_watchpoint_set"] = (
                client.request(f"Z2,{scratch_addr:x},4") == "OK"
            )
            checks["live_watchpoint_clear"] = (
                client.request(f"z2,{scratch_addr:x},4") == "OK"
            )

            checks["live_step"] = client.request("s").startswith("T05")
            regs1_hex = client.request("g")
            regs1 = bytes.fromhex(regs1_hex) if len(regs1_hex) == 384 else b""
            rip1 = reg_q(regs1, 128) if len(regs1) == 192 else 0
            checks["live_step_advanced"] = rip1 != 0 and rip1 != rip0
            orig_bp_byte = client.request(f"m{rip1:x},1")
            checks["live_bp_orig_read"] = len(orig_bp_byte) == 2
            checks["live_breakpoint_set"] = (
                client.request(f"Z0,{rip1:x},1") == "OK"
            )
            checks["live_bp_installed"] = (
                client.request(f"m{rip1:x},1") == "cc"
            )
            checks["live_g_write"] = (
                client.request("G" + orig_regs.hex()) == "OK"
            )
            regs_back = bytes.fromhex(client.request("g"))
            checks["live_g_write_read"] = (
                len(regs_back) == 192 and reg_q(regs_back, 128) == rip0
            )
            checks["live_continue_bp"] = client.request("c").startswith("T05")
            regs_bp = bytes.fromhex(client.request("g"))
            checks["live_bp_rip"] = (
                len(regs_bp) == 192 and reg_q(regs_bp, 128) == rip1
            )
            checks["live_step_over_bp"] = client.request("s").startswith("T05")
            regs2 = bytes.fromhex(client.request("g"))
            checks["live_step_over_advanced"] = (
                len(regs2) == 192 and reg_q(regs2, 128) != rip1
            )
            checks["live_bp_reinstalled"] = (
                client.request(f"m{rip1:x},1") == "cc"
            )
            checks["live_breakpoint_clear"] = (
                client.request(f"z0,{rip1:x},1") == "OK"
            )
            checks["live_bp_restored"] = (
                client.request(f"m{rip1:x},1") == orig_bp_byte
            )
            live_sock.sendall(b"\x03")
            checks["live_interrupt_stopped"] = client.read_reply().startswith("T02")

            checks["live_kill"] = client.request("k") == "OK"
            live_sock.settimeout(2)
            try:
                live_closed = live_sock.recv(1) == b""
            except (socket.timeout, ConnectionResetError):
                live_closed = False
            checks["live_kill_closes_conn"] = live_closed
            live_sock.close()
            live_sock = None
            try:
                live_rc = live_srv.wait(timeout=2)
            except Exception:
                live_rc = -1
            checks["live_server_exit"] = live_rc == 0
        finally:
            if live_sock is not None:
                live_sock.close()
            if live_srv is not None:
                live_srv.terminate()
                try:
                    live_srv.wait(timeout=2)
                except Exception:
                    live_srv.kill()
            if live_pid is not None:
                try:
                    os.kill(live_pid, 9)
                except OSError:
                    pass
            live_log.close()

        # Live backend: interrupt a running launched tracee, then detach cleanly.
        detach_log_path = os.path.join(tmp, "detach.log")
        detach_log = open(detach_log_path, "w")
        detach_srv = None
        detach_sock = None
        detach_pid = None
        try:
            detach_srv = subprocess.Popen(
                [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-live", target],
                stdout=detach_log, stderr=detach_log,
            )
            detach_port = wait_for_port(detach_log_path, detach_srv)
            checks["live_detach_server_started"] = detach_port is not None
            if detach_port is None:
                raise RuntimeError("detach server did not print listening port")
            detach_sock = socket.create_connection(
                ("127.0.0.1", detach_port), timeout=5
            )
            client = RspClient(detach_sock)
            dq = client.request("qC")
            try:
                detach_pid = int(dq[2:], 16)
            except ValueError:
                detach_pid = None
            checks["live_detach_qc"] = detach_pid is not None
            checks["live_detach_halt"] = client.request("?").startswith("T05")
            detach_sock.sendall(rsp_encode("c") + b"\x03")
            checks["live_running_interrupt"] = client.read_reply().startswith("T02")
            checks["live_detach"] = client.request("D") == "OK"
            detach_sock.settimeout(2)
            try:
                detach_closed = detach_sock.recv(1) == b""
            except (socket.timeout, ConnectionResetError):
                detach_closed = False
            checks["live_detach_closes_conn"] = detach_closed
            detach_sock.close()
            detach_sock = None
            try:
                detach_rc = detach_srv.wait(timeout=2)
            except Exception:
                detach_rc = -1
            checks["live_detach_server_exit"] = detach_rc == 0
        finally:
            if detach_sock is not None:
                detach_sock.close()
            if detach_srv is not None:
                detach_srv.terminate()
                try:
                    detach_srv.wait(timeout=2)
                except Exception:
                    detach_srv.kill()
            if detach_pid is not None:
                try:
                    os.kill(detach_pid, 9)
                except OSError:
                    pass
            detach_log.close()

        missing_live = subprocess.run(
            [mcp_bin, "--gdb-listen", "127.0.0.1:0",
             "--gdb-live", "/nonexistent/ws552-missing-live"],
            capture_output=True, text=True, timeout=10,
        )
        checks["live_missing_path_error"] = (
            missing_live.returncode == 2 and "launch failed" in missing_live.stderr
        )
        conflict = subprocess.run(
            [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-live", target,
             "--gdb-core", target],
            capture_output=True, text=True, timeout=10,
        )
        checks["live_core_conflict"] = (
            conflict.returncode == 2 and "cannot be combined" in conflict.stderr
        )
        refused_live = subprocess.run(
            [mcp_bin, "--gdb-listen", "0.0.0.0:0", "--gdb-live", target],
            capture_output=True, text=True, timeout=10,
        )
        checks["live_remote_refused"] = (
            refused_live.returncode == 2
            and "refusing non-loopback" in refused_live.stderr
        )
        bad_attach = subprocess.run(
            [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-attach", "0"],
            capture_output=True, text=True, timeout=10,
        )
        checks["live_bad_attach_pid"] = (
            bad_attach.returncode == 2
            and "invalid --gdb-attach pid" in bad_attach.stderr
        )
        missing_attach = subprocess.run(
            [mcp_bin, "--gdb-listen", "127.0.0.1:0", "--gdb-attach", "999999"],
            capture_output=True, text=True, timeout=10,
        )
        checks["live_attach_error"] = (
            missing_attach.returncode == 2
            and "attach failed" in missing_attach.stderr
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
