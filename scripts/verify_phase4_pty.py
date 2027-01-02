#!/usr/bin/env python3
"""Headless PTY coverage for Phase 4 blure-tui features.

Runs the built binary under a pseudo-terminal (no display or real terminal window), drives
the console/panes/preferences/dialogs, checks sanitized screen frames for clear expected
strings, resizes across wide/narrow sizes, and verifies clean exit.

Usage: python3 scripts/verify_phase4_pty.py [path/to/blure-tui] [path/to/ELF-binary]
"""
import fcntl
import json
import os
import pty
import re
import select
import shutil
import signal
import struct
import subprocess
import sys
import tempfile
import termios
import time


ANSI_CSI_RE = re.compile(r"\x1b\[[0-?]*[ -/]*[@-~]")
ANSI_OSC_RE = re.compile(r"\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)")
ANSI_STRING_RE = re.compile(r"\x1b[P^_X][\s\S]*?(?:\x1b\\|\x07)")
ANSI_ESC_RE = re.compile(r"\x1b[@-Z\\-_]")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b-\x1f\x7f-\x9f]")


def clean_output(data):
    """Strip terminal escapes and unsafe control characters from PTY output."""
    text = bytes(data).decode("utf-8", errors="replace")
    text = ANSI_STRING_RE.sub("", text)
    text = ANSI_OSC_RE.sub("", text)
    text = ANSI_CSI_RE.sub("", text)
    text = ANSI_ESC_RE.sub("", text)
    return CONTROL_RE.sub("", text)


class PtySession:
    def __init__(self, argv, cols=120, rows=40):
        self.cols = cols
        self.rows = rows
        self.master, slave = pty.openpty()
        self._set_winsize_fd(slave, cols, rows)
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
        self.cols = cols
        self.rows = rows
        self._set_winsize_fd(self.master, cols, rows)
        try:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGWINCH)
        except OSError:
            pass
        return before

    def full_frame(self, settle=0.0):
        """Wait for the last action, then force a same-size SIGWINCH full redraw."""
        if settle > 0:
            self.pump(settle)
        mark = len(self.out)
        self.resize(self.cols, self.rows)
        self.pump(0.25)
        return clean_output(self.out[mark:])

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
        if self.proc.poll() is None:
            try:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGTERM)
            except OSError:
                pass
            try:
                self.proc.wait(timeout=1.0)
            except subprocess.TimeoutExpired:
                pass
        try:
            os.close(self.master)
        except OSError:
            pass


def main():
    binary = sys.argv[1] if len(sys.argv) > 1 else "dist/blure-tui"
    target = sys.argv[2] if len(sys.argv) > 2 else "/bin/ls"
    for path, label in ((binary, "blure-tui binary"), (target, "sample binary")):
        if not os.path.exists(path):
            print(f"skip: {label} not found: {path}", file=sys.stderr)
            return 2

    checks = {}
    sess = None
    tmpdir = None
    rc = None
    data = b""
    try:
        # Keep all temp files under /tmp/opencode and clean them up before exit.
        os.makedirs("/tmp/opencode", exist_ok=True)
        tmpdir = tempfile.mkdtemp(prefix="blure-phase4-", dir="/tmp/opencode")
        init_path = os.path.join(tmpdir, "init.txt")
        init_save_path = os.path.join(tmpdir, "init-saved.txt")
        project_path = os.path.join(tmpdir, "project.json")
        plugin_path = os.path.join(tmpdir, "plugin.json")
        with open(init_path, "w") as fh:
            fh.write("seek 0x1000\nseek 0x2000\n")
        with open(plugin_path, "w") as fh:
            json.dump({
                "id": "alpha",
                "name": "Phase4 Plugin",
                "version": "1.0.0",
                "description": "phase4 fixture",
                "commands": [{"name": "upper", "description": "upper", "usage": "upper"}],
                "hooks": ["OnOpen"],
                "permissions": [],
            }, fh)

        sess = PtySession([binary, target])
        sess.pump(1.0)
        initial = clean_output(sess.out)
        entry_match = re.search(r"entry=0x([0-9a-fA-F]+)", initial)
        entry = int(entry_match.group(1), 16) if entry_match else 0x1000
        addr = f"0x{entry:x}"
        addr_plus2 = f"0x{entry + 2:x}"
        addr_plus8 = f"0x{entry + 8:x}"
        unmapped_addr = "0x100000000"

        checks["initial_render"] = (
            "blure-tui" in initial and "ELF64" in initial
            and "[Sections]" in initial and "entry=0x" in initial
        )
        checks["entry_address_parsed"] = entry_match is not None

        def run_command(line, *needles, wait=0.3):
            sess.send(b":")
            sess.pump(0.06)
            sess.send(line.encode("utf-8") + b"\n")
            frame = sess.full_frame(settle=wait)
            return frame, all(n in frame for n in needles)

        def check_command(name, line, *needles, wait=0.3):
            frame, ok = run_command(line, *needles, wait=wait)
            checks[name] = ok
            if not ok:
                print(f"FAIL {name}: {line!r}; missing {needles!r}", file=sys.stderr)
            return frame

        def send_key(data_bytes, wait=0.25):
            sess.send(data_bytes)
            return sess.full_frame(settle=wait)

        def check_key(name, data_bytes, *needles, wait=0.25):
            frame = send_key(data_bytes, wait=wait)
            checks[name] = all(n in frame for n in needles)
            if not checks[name]:
                print(f"FAIL {name}: key {data_bytes!r}; missing {needles!r}", file=sys.stderr)
            return frame

        def send_raw(data_bytes, wait=0.12):
            sess.send(data_bytes)
            sess.pump(wait)

        # --- Phase 4 inspection panes and generic list filter -------------------------
        frame, ok = run_command("symbols")
        checks["pane_symbols"] = (
            ok and "pane Symbols" in frame and "Symbols" in frame
            and ("kind=" in frame or "no symbols" in frame)
        )
        frame, ok = run_command("classes")
        checks["pane_classes"] = (
            ok and "pane Classes" in frame and "Classes" in frame
            and ("no classes" in frame or "class " in frame or "rtti " in frame)
        )
        frame, ok = run_command("globals")
        checks["pane_globals"] = (
            ok and "pane Globals" in frame and "Globals" in frame
            and ("kind=" in frame or "no global data symbols" in frame)
        )
        check_command("pane_headers", "headers", "pane Headers", "Headers", "format=ELF", "bits=64", "endian=")
        check_command("pane_overview", "overview", "pane Overview", "Overview",
                      "analysis: functions=", "annotations: comments=", "config: theme=")

        check_command("filter_pane_sections", "pane sections", "pane Sections", "Sections")
        check_command("filter_apply", "filter .text", 'filter ".text":', "matches",
                      'Sections filter ".text"', ".text")
        check_command("filter_clear_command", "filter", "filter cleared", ".rodata")
        run_command("filter .text", wait=0.2)
        check_key("filter_clear_escape", b"\x1b", "filter cleared", ".rodata")

        # --- Phase 4 tool panes and in-memory write/hexdump ---------------------------
        check_command("heap_view", f"heap {addr} 128", "heap:", "chunks=", "len=128",
                      "heap @ ", "Heap", wait=0.5)
        check_command("basefind_view", "basefind", "basefind:", "candidate(s)",
                      "base=0x", "Basefind", wait=0.6)
        check_command("sdb_set_view", "sdb set demo key value", "sdb: set demo.key",
                      "demo.key=value", "Sdb")
        check_command("sdb_get", "sdb get demo key", "sdb: demo.key=value")
        check_command("sdb_remove", "sdb remove demo key", "sdb: removed demo.key")
        check_command("processes_view", "proc", "processes:", "pid ", "ppid=", "state=",
                      "Processes", wait=0.5)
        check_command("processes_refresh", "proc refresh", "processes:", "Processes", wait=0.5)
        check_command("regprofile_view", "regprofile", "regprofile:", "register(s)",
                      "reg rax 64", "Regprofile")
        check_command("regprofile_arch", "regprofile aarch64", "regprofile:", "aarch64",
                      "reg x0 64")
        check_command("regprofile_parse", "regprofile parse reg r1 32",
                      "regprofile: parsed 1 register(s)", "reg r1 32")
        check_command("regprofile_invalid", "regprofile bogus",
                      "regprofile: unknown architecture")

        check_command("hexdump_view", f"hexdump {addr} 64", "hexdump 0x", "len=64",
                      "Hexdump @ 0x")
        check_command("write_inc", f"write inc {addr} 1", "write inc: 1 byte(s)",
                      "width=1")
        check_command("write_dec", f"write dec {addr} 1", "write dec: 1 byte(s)",
                      "width=1")
        check_command("write_base64", f"write base64 {addr} SGk=", "write base64: 2 byte(s)")
        check_command("write_dup", f"write dup {addr} 2 {addr_plus2}", "write dup: 2 byte(s)")

        # --- Annotations, interval/global flags, rename/var/edit status + errors ------
        check_command("annot_comment_add", f"comment {addr} phase4 note",
                      "comment 0x", "1 total")
        check_command("annot_flag_add", f"flag {addr} 4 phase4flag",
                      "flag phase4flag", "1 total")
        check_command("annot_bookmark_add", f"bookmark {addr} phase4mark",
                      "bookmark 0x", "1 total")
        check_command("annotations_comments_mode", "annotations comments",
                      "annotations comments: 1 row(s)", "Annotations comments", "phase4 note")
        check_command("annotations_flags_mode", "flags",
                      "annotations flags: 1 row(s)", "Annotations flags", "phase4flag")
        check_command("annotations_bookmarks_mode", "bookmarks",
                      "annotations bookmarks: 1 row(s)", "Annotations bookmarks", "phase4mark")
        check_command("annotations_all_mode", "annotations all",
                      "annotations all: 3 row(s)", "phase4 note", "phase4flag", "phase4mark")
        check_command("annotations_invalid_mode", "annotations bogus", "unknown command")
        check_command("interval_flag", f"interval {addr} 4 loopflag",
                      "interval flag loopflag", "total")
        check_command("global_flag", f"global {addr} gvar",
                      "global flag gvar", "size 1")
        check_command("annotations_flags_after_interval_global", "flags",
                      "annotations flags: 3 row(s)", "loopflag", "gvar")

        check_command("rename_apply", f"rename {addr} phase4_fn",
                      "rename: 0x", "phase4_fn", "override(s)")
        check_command("rename_unknown", "rename missing_fn new_name",
                      "rename: unknown function")
        check_command("unrename_apply", f"unrename {addr}", "unrename: removed override")
        check_command("unrename_unknown", "unrename missing_fn",
                      "unrename: unknown function")
        check_command("var_list_empty", f"var list {addr}", "vars @ 0x", "none")
        check_command("var_add_arg", f"var add {addr} argc arg int",
                      "var add:", "index=0", "name=argc", "1 variable(s)")
        check_command("var_add_local", f"var add {addr} buf local char *",
                      "var add:", "index=1")
        check_command("var_list_two", f"var list {addr}",
                      "2 variable(s)", "name=argc", "name=buf")
        check_command("var_rename", f"var rename {addr} 0 argc2",
                      "var rename:", "-> argc2")
        check_command("var_type", f"var type {addr} 0 unsigned long",
                      "var type:", "type=unsigned long")
        check_command("var_comment", f"var comment {addr} 0 phase4 comment",
                      "var comment:", "comment=phase4 comment")
        check_command("var_remove", f"var remove {addr} 0",
                      "var remove:", "remaining")
        check_command("var_unknown_function", "var list missing_fn",
                      "var list: unknown function")
        check_command("var_unknown_variable", f"var remove {addr} nope",
                      "unknown variable")
        check_command("editstr_apply", f"editstr {addr} Hi", "editstr: wrote 2 byte(s)")
        check_command("editstr_unmapped", f"editstr {unmapped_addr} hi",
                      "editstr:", "not mapped")
        check_command("editinsn_apply", f"editinsn {addr} ret",
                      "editinsn: wrote 1 byte(s)", "(c3)")
        check_command("editinsn_invalid", f"editinsn {addr} bogus_instruction",
                      "editinsn:", "unknown")

        # --- Preferences pane category edits ------------------------------------------
        check_command("prefs_view", "prefs", "Preferences",
                      "categories: general display analysis plugins",
                      "categories: symbols init-file", "themes:", "keymaps:", "layouts:")
        check_key("prefs_edit_general", b"\n",
                  "config: default_disasm_count=32 (session only)")
        send_raw(b"jjj")
        check_key("prefs_edit_theme", b"\n", "config: theme=light (session only)")
        send_raw(b"jjjj")
        check_key("prefs_edit_show_bytes", b"\n", "config: show_bytes=false (session only)")
        send_raw(b"jjj")
        check_key("prefs_edit_analysis", b"\n", "config: graph_max_nodes=64 (session only)")
        send_raw(b"jj")
        check_key("prefs_edit_debug", b"\n", "config: debug_verbose=true (session only)")
        send_raw(b"j")
        check_key("prefs_edit_plugins", b"\n", "config: plugins_auto_load=true (session only)")
        send_raw(b"jj")
        check_key("prefs_edit_symbols", b"\n", "config: symbols_demangle=false (session only)")
        send_raw(b"jj")
        check_key("prefs_edit_init_file", b"\n",
                  "config: init_file=~/.config/blure/init (session only)")
        check_command("config_restore_debug", "config set debug_verbose false",
                      "config: debug_verbose=false")
        check_command("config_restore_show_bytes", "config set show_bytes true",
                      "config: show_bytes=true")
        check_command("theme_restore_dark", "theme dark", "theme dark")

        # --- Layout presets -----------------------------------------------------------
        check_command("layout_list", "layout list", "layout: wide", "known:")
        check_command("layout_wide", "layout wide", "layout wide")
        check_command("layout_next_tall", "layout next", "layout tall")
        check_command("layout_compact", "layout compact", "layout compact")
        check_command("layout_next_focus", "layout next", "layout focus")
        check_command("layout_next_wide", "layout next", "layout wide")
        check_command("layout_invalid", "layout bogus", "unknown layout")

        # --- Custom theme edit/reset --------------------------------------------------
        check_command("theme_select_dark", "theme dark", "theme dark")
        check_command("theme_list_default", "theme list",
                      "themes: dark light solarized mono", "active=dark")
        check_command("theme_edit", "theme edit accent #ff0000",
                      "theme custom: accent=#ff0000")
        check_command("theme_list_custom", "theme list", "active=custom")
        check_command("theme_edit_unknown_role", "theme edit bogus #00ff00", "unknown role")
        check_command("theme_edit_invalid_hex", "theme edit accent #12zzzz", "invalid color")
        check_command("theme_reset", "theme reset", "theme reset to dark")
        check_command("theme_list_after_reset", "theme list", "active=dark")

        # --- Custom keymap bind/unbind/reset ------------------------------------------
        check_command("keymap_select_default", "keymap default", "keymap default")
        check_command("keymap_list_default", "keymap list",
                      "keymaps: default arrows", "active=default")
        check_command("keymap_bind", "keymap bind down x", "keymap: bound down to x")
        check_command("keymap_list_custom", "keymap list", "active=custom")
        check_command("keymap_bind_unknown_action", "keymap bind bogus y", "unknown action")
        check_command("keymap_bind_invalid_key", "keymap bind down zzz", "invalid key")
        check_command("keymap_unbind", "keymap unbind j", "keymap: unbound j")
        check_command("keymap_unbind_missing", "keymap unbind j", "key not bound: j")
        check_command("keymap_reset", "keymap reset", "keymap reset to default")
        check_command("keymap_list_after_reset", "keymap list", "active=default")

        # --- Init overlay open/edit/save/close ----------------------------------------
        missing_init = os.path.join(tmpdir, "missing-init.txt")
        check_command("init_missing_file", f"init {missing_init}", "init: cannot read")
        check_command("init_overlay_open", f"init {init_path}",
                      "init: loaded 2 line(s) from", "Init  (Esc closes)",
                      "0: seek 0x1000", "1: seek 0x2000")
        frame = check_key("init_overlay_close_escape", b"\x1b",
                          "init: loaded 2 line(s) from")
        checks["init_overlay_closed"] = "Init  (Esc closes)" not in frame
        check_command("init_overlay_reopen", "init reload",
                      "init: loaded 2 line(s) from", "Init  (Esc closes)")
        check_command("init_append", "init append seek 0x3000",
                      "init: appended line 2 (3 lines)", "2: seek 0x3000")
        check_command("init_set", "init set 1 seek 0x1500",
                      "init: line 1 updated", "1: seek 0x1500")
        check_command("init_set_out_of_range", "init set 9 nope", "out of range")
        check_command("init_save", f"init save {init_save_path}", "init: saved")
        saved_init_ok = False
        if os.path.exists(init_save_path):
            with open(init_save_path) as fh:
                saved_text = fh.read()
            saved_init_ok = "seek 0x1500" in saved_text and "seek 0x3000" in saved_text
        checks["init_save_file"] = saved_init_ok
        frame = check_key("init_overlay_close_after_save", b"\x1b", "init: saved")
        checks["init_overlay_closed_after_save"] = "Init  (Esc closes)" not in frame

        # --- Tasks / projects / plugins ------------------------------------------------
        check_command("tasks_empty", "tasks", "pane Tasks", "Tasks", "no tasks")
        check_command("task_create", "task create phase4 job 10",
                      "task: created 1", "1 queued 0/10 phase4 job")
        check_command("task_start", "task start 1", "task: started 1")
        check_command("task_update", "task update 1 5 halfway",
                      "task: updated 1 progress=5", "5/10 phase4 job halfway")
        check_command("task_finish_failed", "task finish 1 failed boom",
                      "task: finished 1 failed", "1 failed 5/10 phase4 job boom")
        check_command("task_cancel_unknown", "task cancel 99", "unknown task id")
        check_command("task_list", "task list", "task: 1 task(s)", "phase4 job")
        check_command("task_clear", "task clear", "task: cleared 1 task(s)")

        check_command("project_add", f"project add {target}", "project: added 0")
        check_command("project_label", "project label 0 ls-main", "project: label 0=ls-main")
        check_command("project_seek", "project seek 0 0x401000", "project: seek 0=0x401000")
        check_command("project_comment", "project comment 0 phase4 note",
                      "project: comment 0 added (1 comments)")
        check_command("project_notes", "project notes phase4 notes", "project: notes set")
        check_command("project_pane", "projects", "pane Projects", "Projects (1/1)",
                      "label=ls-main", "notes=phase4 notes")
        check_command("project_save", f"project save {project_path}", "project: saved")
        checks["project_save_file"] = os.path.exists(project_path)
        check_command("project_notes_clear", "project notes clear", "project: notes cleared")
        check_command("project_load", f"project load {project_path}",
                      "project: loaded 1 binaries")
        check_command("project_switch_out_of_range", "project switch 9",
                      "project: index 9 out of range")

        check_command("plugin_load", f"plugin load {plugin_path}", "loaded plugin alpha")
        check_command("plugin_list_pane", "plugin list", "plugins: 1 registered",
                      "alpha v1.0.0 enabled", "Plugins")
        check_command("plugin_show", "plugin show alpha",
                      "plugin alpha Phase4 Plugin v1.0.0 enabled", "commands=1")
        check_command("plugin_host_load", f"plugin host load {plugin_path}",
                      "plugin host: loaded alpha")
        check_command("plugin_host_list", "plugin host list",
                      "plugin host: 1 plugin(s)", "alpha@1.0.0:validated")
        check_command("plugin_host_enable", "plugin host enable alpha",
                      "plugin host: enabled alpha")
        check_command("plugin_host_commands", "plugin host commands",
                      "plugin host commands:", "upper@alpha")
        check_command("plugin_runtime_state_set", "plugin runtime state set alpha k1 v1",
                      "plugin runtime state: set alpha.k1 (1 entries)",
                      "runtime: state=1 log=0", "state alpha.k1=v1")
        check_command("plugin_runtime_state_get", "plugin runtime state get alpha k1",
                      "plugin runtime state: alpha.k1=v1")
        check_command("plugin_runtime_command", "plugin runtime command upper aBc",
                      "plugin runtime: alpha upper: ABC")
        check_command("plugin_runtime_hook", "plugin runtime hooks on_open hello",
                      "plugin runtime: hook OnOpen delivered=1 denied=0 error=0")
        check_command("plugin_runtime_log", "plugin runtime log",
                      "plugin runtime log: 2 record(s)", "alpha OnOpen")
        check_command("plugin_runtime_log_clear", "plugin runtime log clear",
                      "plugin runtime log: cleared 2 record(s)")
        check_command("plugin_runtime_state_clear", "plugin runtime state clear alpha",
                      "plugin runtime state: cleared alpha (1 removed)")
        check_command("plugin_host_disable", "plugin host disable alpha",
                      "plugin host: disabled alpha")
        check_command("plugin_host_remove", "plugin host remove alpha",
                      "plugin host: removed alpha")

        # --- Resizes across wide and narrow terminals ---------------------------------
        check_command("overview_before_resize", "overview", "pane Overview", "Overview")
        for cols, rows in ((80, 24), (60, 20), (40, 12)):
            mark = sess.resize(cols, rows)
            sess.pump(0.4)
            seg = clean_output(sess.out[mark:])
            checks[f"resize_{cols}x{rows}_redraw"] = len(seg) > 0
            checks[f"resize_{cols}x{rows}_overview"] = "Overview" in seg
        frame, ok = run_command("version", wait=0.3)
        checks["command_after_narrow_resize"] = (
            ok and re.search(r"blure-tui \d+\.\d+\.\d+", frame) is not None
            and "Overview" in frame
        )
        mark = sess.resize(120, 40)
        sess.pump(0.4)
        seg = clean_output(sess.out[mark:])
        checks["resize_120x40_redraw"] = len(seg) > 0
        checks["resize_120x40_overview"] = "Overview" in seg

        sess.send(b"q")
        sess.pump(0.5)
        rc = sess.wait()
        data = bytes(sess.out)
    finally:
        if sess is not None:
            sess.close()
        if tmpdir is not None:
            shutil.rmtree(tmpdir, ignore_errors=True)

    clean_data = clean_output(data)
    checks["clean_exit"] = rc == 0
    checks["alt_screen_restored"] = b"\x1b[?1049l" in data
    checks["no_failure_text"] = (
        "blood failure" not in clean_data and "panicked" not in clean_data
    )
    checks["total_bytes"] = len(data) > 2000

    passed = sum(1 for value in checks.values() if value)
    total = len(checks)
    ok = passed == total
    print(json.dumps({
        "ok": ok,
        "exit": rc,
        "bytes": len(data),
        "checks_passed": passed,
        "checks_total": total,
        "checks": checks,
    }, indent=2))
    print(f"summary: {passed}/{total} checks passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
