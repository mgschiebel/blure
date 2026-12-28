#!/usr/bin/env python3
"""Headless PTY verification for cutter-tui: keyboard input, resize/SIGWINCH, clean exit.

Runs without a display or real terminal window (pure pseudo-terminal), so it is safe in CI
and on desktop setups where resizing a terminal window would affect the desktop itself.

Usage: python3 scripts/verify_tui_pty.py [path/to/cutter-tui] [path/to/ELF-binary]
"""
import fcntl
import json
import os
import pty
import select
import signal
import struct
import subprocess
import sys
import termios
import time


class PtySession:
    def __init__(self, argv):
        self.master, slave = pty.openpty()
        self._set_winsize_fd(slave, 120, 40)
        env = dict(os.environ)
        env["TERM"] = "xterm-256color"
        env["LANG"] = "C.UTF-8"
        self.proc = subprocess.Popen(
            argv, stdin=slave, stdout=slave, stderr=slave, env=env,
            start_new_session=True, close_fds=True,
        )
        os.close(slave)
        self.out = bytearray()

    @staticmethod
    def _set_winsize_fd(fd, cols, rows):
        fcntl.ioctl(fd, termios.TIOCSWINSZ, struct.pack("HHHH", rows, cols, 0, 0))

    def pump(self, seconds):
        end = time.time() + seconds
        while time.time() < end:
            r, _, _ = select.select([self.master], [], [], 0.05)
            if r:
                try:
                    chunk = os.read(self.master, 65536)
                except OSError:
                    return
                if not chunk:
                    return
                self.out.extend(chunk)

    def send(self, data):
        os.write(self.master, data)

    def resize(self, cols, rows):
        before = len(self.out)
        self._set_winsize_fd(self.master, cols, rows)
        try:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGWINCH)
        except OSError:
            pass
        return before

    def wait(self, timeout=3.0):
        try:
            return self.proc.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            except OSError:
                pass
            try:
                self.proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                pass
            return None

    def close(self):
        try:
            os.close(self.master)
        except OSError:
            pass


def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else "dist/cutter-tui"
    target = sys.argv[2] if len(sys.argv) > 2 else "/bin/ls"
    for path, label in ((binary, "cutter-tui binary"), (target, "sample binary")):
        if not os.path.exists(path):
            print(f"skip: {label} not found: {path}", file=sys.stderr)
            return 2

    sess = PtySession([binary, target])
    checks = {}

    sess.pump(0.8)
    initial = bytes(sess.out).decode("utf-8", errors="replace")
    checks["initial_render"] = ("cutter-tui" in initial) and ("ELF64" in initial) and ("[Sections]" in initial)

    mark = sess.resize(80, 24)
    sess.pump(0.5)
    checks["resize_80x24_redraw"] = len(sess.out) > mark
    seg = mark
    sess.send(b"6")
    sess.pump(0.4)
    checks["key_after_resize"] = b"Disassembly" in bytes(sess.out[seg:])

    mark = sess.resize(60, 20)
    sess.pump(0.4)
    checks["resize_60x20_redraw"] = len(sess.out) > mark
    seg = mark
    sess.send(b"3")
    sess.pump(0.4)
    checks["imports_after_resize"] = b"Imports" in bytes(sess.out[seg:])

    mark = sess.resize(40, 12)
    sess.pump(0.4)
    checks["resize_40x12_redraw"] = len(sess.out) > mark
    seg = mark
    sess.send(b"7")
    sess.pump(0.4)
    checks["hexdump_after_resize"] = b"Hexdump" in bytes(sess.out[seg:])

    # Mouse: click the "Imports" tab in the wide layout, then a sidebar row (select + activate).
    sess.resize(120, 40)
    sess.pump(0.4)
    mark = len(sess.out)
    sess.send(b"\x1b[<0;27;4M")  # press Imports tab (1-based col 27, row 4)
    sess.pump(0.2)
    sess.send(b"\x1b[<0;27;4m")
    sess.pump(0.3)
    checks["mouse_tab_click"] = b"Imports" in bytes(sess.out[mark:])

    mark = len(sess.out)
    sess.send(b"\x1b[<0;9;7M")  # press sidebar row 1 (col 9, row 7)
    sess.pump(0.2)
    sess.send(b"\x1b[<0;9;7m")
    sess.pump(0.2)
    sess.send(b"\x1b[<0;9;7M")  # press again on selected row -> activate
    sess.pump(0.2)
    sess.send(b"\x1b[<0;9;7m")
    sess.pump(0.3)
    checks["mouse_double_click_row"] = b"Disassembly" in bytes(sess.out[mark:])

    mark = len(sess.out)
    sess.send(b"\x1b[<65;5;5M")  # wheel down in disassembly pane
    sess.pump(0.3)
    checks["mouse_wheel_redraw"] = len(sess.out) > mark

    sess.send(b"q")
    sess.pump(0.5)
    rc = sess.wait()
    data = bytes(sess.out)
    sess.close()

    text = data.decode("utf-8", errors="replace")
    checks["clean_exit"] = rc == 0
    checks["alt_screen_restored"] = b"\x1b[?1049l" in data
    checks["no_failure_text"] = ("blood failure" not in text) and ("panicked" not in text)
    checks["total_bytes"] = len(data) > 2000

    ok = all(checks.values())
    print(json.dumps({"ok": ok, "exit": rc, "bytes": len(data), "checks": checks}, indent=2))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
