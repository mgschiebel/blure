#!/usr/bin/env python3
"""Scans tracked files (including Markdown docs) for secret-like material.

Exit code 0 when clean, 1 when a finding is reported. Findings never print the matched value.
Usage: python3 scripts/check_secrets.py [--paths FILE...]
"""
import os
import re
import subprocess
import sys


ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Built via concatenation so this scanner does not itself contain secret-shaped literals.
RULES = [
    ("private-key", re.compile("-{5}BEGIN [A-Z0-9 ]*PRIVATE" + " KEY-{5}")),
    ("github-token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("github-pat", re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    ("aws-access-key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("slack-token", re.compile(r"xox[baprs]-[0-9A-Za-z-]{10,}")),
    ("gitlab-token", re.compile(r"glpat-[0-9A-Za-z_-]{20,}")),
    ("api-secret-key", re.compile(r"sk-(?:live|test)?[0-9A-Za-z]{20,}")),
    (
        "jwt",
        re.compile(
            r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"
        ),
    ),
    (
        "bearer-literal",
        re.compile(r"(?i)Authorization\s*:\s*Bearer\s+[A-Za-z0-9._~+/-]{16,}"),
    ),
]
MD_ASSIGNMENT = re.compile(
    r"(?i)\b(password|passwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|token)"
    r"\s*[:=]\s*[\"'`]?([A-Za-z0-9+/=_.-]{16,})"
)
PLACEHOLDER_RE = re.compile(
    r"(?i)(example|placeholder|changeme|redacted|dummy|fixture|your[_-]|test[_-])"
)
SECRET_FILE_RE = re.compile(
    r"(?i)(^|/)(\.env(\.|$)|id_(rsa|ed25519|ecdsa)|secrets?\.|.*\.(pem|key|p12|pfx|crt|cer|der|kdbx)$)"
)


def tracked_files():
    out = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    return [
        os.path.join(ROOT, p.decode("utf-8", "replace"))
        for p in out.split(b"\0")
        if p
    ]


def scan_file(path):
    rel = os.path.relpath(path, ROOT)
    findings = []
    if SECRET_FILE_RE.search(rel.replace(os.sep, "/")):
        findings.append((rel, 0, "secret-filename"))
    try:
        with open(path, "rb") as fh:
            raw = fh.read(5 * 1024 * 1024 + 1)
    except OSError:
        return findings
    if len(raw) > 5 * 1024 * 1024 or b"\x00" in raw[:8192]:
        return findings
    text = raw.decode("utf-8", "replace")
    is_md = rel.lower().endswith((".md", ".markdown"))
    for lineno, line in enumerate(text.splitlines(), 1):
        for name, pat in RULES:
            if pat.search(line):
                findings.append((rel, lineno, name))
        if is_md:
            for m in MD_ASSIGNMENT.finditer(line):
                value = m.group(2)
                if not PLACEHOLDER_RE.search(value):
                    findings.append((rel, lineno, "md-secret-assignment"))
    return findings


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--paths":
        files = [os.path.abspath(p) for p in sys.argv[2:]]
    else:
        files = tracked_files()
    findings = []
    for path in files:
        if os.path.isfile(path):
            findings.extend(scan_file(path))
    if findings:
        for rel, line, rule in findings:
            print(f"{rel}:{line}: {rule}")
        print(f"secret scan failed: {len(findings)} finding(s); values redacted")
        return 1
    print(f"secret scan ok: {len(files)} files")
    return 0


if __name__ == "__main__":
    sys.exit(main())
