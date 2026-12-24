#!/usr/bin/env python3
"""Scan a repository for secrets, internal paths, private IPs, personal emails, and open-source hygiene."""
from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "out",
    ".venv",
    "venv",
    "__pycache__",
    ".vercel",
}

BINARY_EXTS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".gif",
    ".webp",
    ".ico",
    ".pdf",
    ".zip",
    ".tar",
    ".gz",
    ".woff",
    ".woff2",
    ".ttf",
    ".otf",
    ".mp4",
    ".mov",
    ".sqlite",
    ".db",
    ".exe",
    ".dll",
}

PATTERNS: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "critical",
        "secret",
        re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH |DSA )?PRIVATE KEY-----"),
        "Private cryptographic key material detected",
    ),
    (
        "critical",
        "secret",
        re.compile(r"\b(ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9]{20,}|xox[baprs]-[A-Za-z0-9-]{10,})\b"),
        "Possible API key or access token detected",
    ),
    (
        "high",
        "internal-path",
        re.compile(r"(?:[A-Za-z]:\\Users\\[^\\\s\"']+|\\\\[A-Za-z0-9_.-]+\\[A-Za-z0-9$_.-]+|/Users/[A-Za-z0-9._-]+/|/home/[A-Za-z0-9._-]+/)"),
        "Hardcoded local user directory or Windows UNC share path",
    ),
    (
        "high",
        "private-network",
        re.compile(r"\b(?:10\.\d{1,3}\.\d{1,3}\.\d{1,3}|192\.168\.\d{1,3}\.\d{1,3}|172\.(?:1[6-9]|2\d|3[0-1])\.\d{1,3}\.\d{1,3})\b"),
        "RFC1918 private IP address referenced",
    ),
    (
        "high",
        "private-network",
        re.compile(r"\b[a-z0-9-]+\.(?:internal|corp|lan|intranet)\b", re.IGNORECASE),
        "Internal-looking corporate/LAN hostname referenced",
    ),
    (
        "medium",
        "email",
        re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b"),
        "Email address found (verify if intended to be public)",
    ),
]


def redact(text: str) -> str:
    if "PRIVATE KEY" in text:
        return "<REDACTED PRIVATE KEY>"
    return re.sub(r"(ghp_|github_pat_|AKIA|sk-|xox[baprs]-)[A-Za-z0-9_-]{6,}", r"\1<REDACTED>", text)[:140]


def check_hygiene(root: Path) -> list[dict]:
    issues: list[dict] = []
    for required in ("README.md", "LICENSE", ".gitignore"):
        if not (root / required).exists():
            issues.append(
                {
                    "severity": "medium",
                    "category": "hygiene",
                    "file": required,
                    "line": 0,
                    "message": f"Missing {required} at repository root",
                    "snippet": "",
                }
            )
    for env_name in (".env", ".env.local", ".env.production"):
        if (root / env_name).exists():
            issues.append(
                {
                    "severity": "critical",
                    "category": "secret",
                    "file": env_name,
                    "line": 0,
                    "message": f"Environment file '{env_name}' exists in working tree; ensure it is gitignored and never committed",
                    "snippet": "",
                }
            )
    return issues


def scan_git_authors(root: Path) -> list[dict]:
    if not (root / ".git").exists():
        return []
    try:
        out = subprocess.check_output(
            ["git", "log", "-n", "30", "--format=%ae"],
            cwd=str(root),
            text=True,
            stderr=subprocess.DEVNULL,
        )
    except Exception:
        return []

    findings: list[dict] = []
    seen: set[str] = set()
    for email in (line.strip() for line in out.splitlines() if line.strip()):
        if email in seen or email.endswith("@users.noreply.github.com"):
            continue
        seen.add(email)
        findings.append(
            {
                "severity": "medium",
                "category": "git-history-email",
                "file": ".git",
                "line": 0,
                "message": "Non-noreply author email found in recent git commits",
                "snippet": email,
            }
        )
    return findings


def scan_repo(root: Path, include_git_log: bool) -> dict:
    findings = check_hygiene(root)
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() in BINARY_EXTS or fname == "package-lock.json":
                continue
            try:
                if fpath.stat().st_size > 1_500_000:
                    continue
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            files_scanned += 1
            rel = fpath.relative_to(root).as_posix()
            for lineno, line in enumerate(text.splitlines(), start=1):
                for severity, category, pattern, message in PATTERNS:
                    if pattern.search(line):
                        findings.append(
                            {
                                "severity": severity,
                                "category": category,
                                "file": rel,
                                "line": lineno,
                                "message": message,
                                "snippet": redact(line.strip()),
                            }
                        )

    if include_git_log:
        findings.extend(scan_git_authors(root))

    counts = {lvl: sum(1 for f in findings if f["severity"] == lvl) for lvl in ("critical", "high", "medium")}
    verdict = "FAIL" if counts["critical"] > 0 or counts["high"] > 0 else ("PASS_WITH_NOTES" if counts["medium"] > 0 else "PASS")

    return {
        "root": str(root.resolve()),
        "files_scanned": files_scanned,
        "summary": {**counts, "verdict": verdict},
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Sanitize-check a repo before open-sourcing.")
    parser.add_argument("target", nargs="?", default=".", help="Path to repository root")
    parser.add_argument("--scan-git-log", action="store_true", help="Also inspect recent git commit author emails")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    root = Path(args.target)
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    report = scan_repo(root, args.scan_git_log)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(f"Open-Source Readiness Scan: {s['verdict']}")
        print(
            f"Scanned {report['files_scanned']} files | Critical: {s['critical']} | High: {s['high']} | Medium: {s['medium']}"
        )
        for item in report["findings"]:
            loc = f"{item['file']}:{item['line']}" if item["line"] else item["file"]
            print(f"  [{item['severity'].upper()}] {loc} ({item['category']}) - {item['message']}")
            if item["snippet"]:
                print(f"      {item['snippet']}")
    return 0 if report["summary"]["critical"] == 0 and report["summary"]["high"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
