#!/usr/bin/env python3
"""Run generated binary fixtures through blure-mcp over stdio.

Usage: python3 tests/corpus_check.py [--mcp PATH] [--fixtures DIR]
       python3 tests/corpus_check.py [--mcp PATH] [FIXTURE_DIR]

Default mcp binary is dist/blure-mcp; default fixture dir is tests/generated_corpus.
Generate fixtures first with tests/generate_corpus.py.
"""
import argparse
import json
import os
import select
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import generate_corpus  # noqa: E402


class McpClient:
    def __init__(self, binary, timeout=10.0):
        self.timeout = timeout
        self.stderr = tempfile.TemporaryFile()
        self.proc = subprocess.Popen(
            [binary],
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=self.stderr,
            bufsize=0,
        )
        self.buf = b""
        self.next_id = 0

    def alive(self):
        return self.proc.poll() is None

    def send(self, msg):
        raw = (json.dumps(msg, separators=(",", ":")) + "\n").encode("utf-8")
        try:
            self.proc.stdin.write(raw)
            self.proc.stdin.flush()
        except (BrokenPipeError, OSError) as exc:
            raise RuntimeError(f"write failed: {exc}") from exc

    def _read_line(self, timeout):
        deadline = time.monotonic() + timeout
        while b"\n" not in self.buf:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError("timed out waiting for server response")
            ready, _, _ = select.select([self.proc.stdout], [], [], remaining)
            if not ready:
                if self.proc.poll() is not None:
                    raise EOFError(f"server exited with code {self.proc.returncode}")
                continue
            chunk = os.read(self.proc.stdout.fileno(), 65536)
            if not chunk:
                raise EOFError(f"server closed stdout (exit {self.proc.poll()})")
            self.buf += chunk
        line, self.buf = self.buf.split(b"\n", 1)
        return line.strip()

    def request(self, method, params=None):
        self.next_id += 1
        rid = self.next_id
        msg = {"jsonrpc": "2.0", "id": rid, "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)
        deadline = time.monotonic() + self.timeout
        while True:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                raise TimeoutError(f"timed out waiting for response to {method} (id {rid})")
            line = self._read_line(remaining)
            if not line:
                continue
            try:
                resp = json.loads(line.decode("utf-8", errors="replace"))
            except json.JSONDecodeError as exc:
                raise RuntimeError(f"invalid JSON from server: {exc}: {line[:200]!r}") from exc
            if resp.get("id") == rid:
                return resp
            # Ignore server notifications or unrelated ids.

    def notify(self, method, params=None):
        msg = {"jsonrpc": "2.0", "method": method}
        if params is not None:
            msg["params"] = params
        self.send(msg)

    def call_tool(self, name, arguments):
        return self.request("tools/call", {"name": name, "arguments": arguments})

    def stderr_text(self):
        try:
            self.stderr.seek(0)
            return self.stderr.read().decode("utf-8", errors="replace")
        except OSError:
            return ""

    def shutdown(self):
        if self.proc.stdin and not self.proc.stdin.closed:
            try:
                self.proc.stdin.close()
            except OSError:
                pass
        if self.proc.poll() is None:
            try:
                return self.proc.wait(timeout=5.0)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
                try:
                    self.proc.wait(timeout=2.0)
                except subprocess.TimeoutExpired:
                    self.proc.kill()
                    self.proc.wait(timeout=2.0)
                return None
        return self.proc.returncode

    def kill(self):
        if self.proc.poll() is None:
            self.proc.kill()
            try:
                self.proc.wait(timeout=2.0)
            except subprocess.TimeoutExpired:
                pass
        try:
            self.stderr.close()
        except OSError:
            pass


def error_text(resp):
    if "error" in resp:
        return json.dumps(resp["error"], ensure_ascii=False)
    result = resp.get("result")
    if isinstance(result, dict):
        content = result.get("content")
        if isinstance(content, list) and content:
            first = content[0]
            if isinstance(first, dict) and isinstance(first.get("text"), str):
                return first["text"]
    return ""


def extract_format(resp):
    result = resp.get("result")
    if not isinstance(result, dict) or result.get("isError"):
        return None
    structured = result.get("structuredContent")
    if isinstance(structured, dict) and isinstance(structured.get("format"), str):
        return structured["format"]
    content = result.get("content")
    if isinstance(content, list) and content:
        text = content[0].get("text") if isinstance(content[0], dict) else None
        if isinstance(text, str):
            try:
                parsed = json.loads(text)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, dict) and isinstance(parsed.get("format"), str):
                return parsed["format"]
    return None


def main():
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
    default_fixtures = os.path.join(os.path.dirname(os.path.abspath(__file__)), "generated_corpus")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mcp", default=os.path.join("dist", "blure-mcp"),
                        help="path to blure-mcp binary (default: dist/blure-mcp)")
    parser.add_argument("--fixtures", default=None, help="fixture directory")
    parser.add_argument("fixtures_pos", nargs="?", default=None, help="fixture directory")
    args = parser.parse_args()

    mcp_path = args.mcp if os.path.isabs(args.mcp) else os.path.join(root, args.mcp)
    fixture_dir = args.fixtures or args.fixtures_pos or default_fixtures
    fixture_dir = fixture_dir if os.path.isabs(fixture_dir) else os.path.join(root, fixture_dir)

    if not os.path.isfile(mcp_path):
        print(f"error: blure-mcp binary not found: {mcp_path}", file=sys.stderr)
        return 2
    missing = [spec["name"] for spec in generate_corpus.FIXTURES
               if not os.path.isfile(os.path.join(fixture_dir, spec["name"]))]
    if missing:
        print(f"error: missing fixtures in {fixture_dir}: {', '.join(missing)}", file=sys.stderr)
        print("run: python3 tests/generate_corpus.py " + fixture_dir, file=sys.stderr)
        return 2

    passed = 0
    failed = 0
    results = []
    client = McpClient(mcp_path)
    handshake_ok = False
    try:
        init = client.request("initialize", {
            "protocolVersion": "2025-11-25",
            "capabilities": {},
            "clientInfo": {"name": "blure-corpus-check", "version": "1"},
        })
        if "error" in init or "result" not in init:
            raise RuntimeError(f"initialize failed: {error_text(init) or init}")
        client.notify("notifications/initialized")
        handshake_ok = True

        crashed = None
        for spec in generate_corpus.FIXTURES:
            name = spec["name"]
            path = os.path.join(fixture_dir, name)
            if crashed is not None:
                results.append((False, name, f"not run: {crashed}"))
                failed += 1
                continue
            try:
                resp = client.call_tool("open", {"path": path})
            except Exception as exc:  # timeout, EOF, protocol error
                crashed = f"transport failure on {name}: {exc}"
                results.append((False, name, crashed))
                failed += 1
                if client.alive():
                    client.kill()
                continue
            if spec["malformed"]:
                is_error = (resp.get("result") or {}).get("isError") if isinstance(resp.get("result"), dict) else False
                handled = ("error" in resp) or bool(is_error)
                if not handled:
                    results.append((False, name, f"expected graceful error, got {resp!r}"))
                    failed += 1
                elif not client.alive():
                    crashed = f"server exited with code {client.proc.returncode} after {name}"
                    results.append((False, name, crashed))
                    failed += 1
                else:
                    reason = error_text(resp).splitlines()[0] if error_text(resp) else "handled"
                    results.append((True, name, f"malformed handled: {reason}"))
                    passed += 1
            else:
                expected = spec["format"]
                if not client.alive():
                    crashed = f"server exited with code {client.proc.returncode} after {name}"
                    results.append((False, name, crashed))
                    failed += 1
                    continue
                if resp.get("error") or (isinstance(resp.get("result"), dict) and resp["result"].get("isError")):
                    results.append((False, name, f"expected {expected}, got error: {error_text(resp)}"))
                    failed += 1
                else:
                    actual = extract_format(resp)
                    if actual != expected:
                        results.append((False, name, f"expected format {expected!r}, got {actual!r}"))
                        failed += 1
                    else:
                        results.append((True, name, f"format {actual}"))
                        passed += 1

        if handshake_ok:
            rc = client.shutdown()
            if rc is None:
                results.append((False, "clean_exit", "server did not exit after stdin EOF"))
                failed += 1
            elif rc != 0:
                results.append((False, "clean_exit", f"server exit code {rc}"))
                failed += 1
            else:
                results.append((True, "clean_exit", "exit 0"))
                passed += 1
            if not client.alive():
                err = client.stderr_text().strip()
                if err:
                    results.append((False, "stderr", err.splitlines()[-1]))
                    failed += 1
    except Exception as exc:
        results.append((False, "handshake", str(exc)))
        failed += 1
        client.kill()
    finally:
        if client.alive():
            client.kill()
        try:
            client.stderr.close()
        except OSError:
            pass

    for ok, name, detail in results:
        print(f"{'PASS' if ok else 'FAIL'} {name}: {detail}")
    total = passed + failed
    print(f"corpus check: {passed}/{total} passed, {failed} failed")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
