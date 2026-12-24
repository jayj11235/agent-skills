#!/usr/bin/env python3
"""Deterministic scanner for third-party telemetry, CDNs, and runtime network calls in web repos."""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

SKIP_DIRS = {
    ".git",
    "node_modules",
    ".next",
    "dist",
    "build",
    "out",
    ".vercel",
    ".turbo",
    "coverage",
    "__pycache__",
}

CODE_EXTS = {
    ".html",
    ".htm",
    ".js",
    ".jsx",
    ".mjs",
    ".cjs",
    ".ts",
    ".tsx",
    ".css",
    ".scss",
    ".vue",
    ".svelte",
    ".astro",
}

ANALYTICS_PACKAGES = {
    "@vercel/analytics",
    "@vercel/speed-insights",
    "posthog-js",
    "mixpanel-browser",
    "@amplitude/analytics-browser",
    "plausible-tracker",
    "@sentry/browser",
    "@sentry/nextjs",
    "@sentry/react",
    "react-ga",
    "react-ga4",
    "gtag",
    "hotjar",
    "@segment/analytics-next",
    "fathom-client",
    "clarity-js",
}

RULES: list[tuple[str, str, re.Pattern[str], str]] = [
    (
        "high",
        "telemetry",
        re.compile(
            r"(googletagmanager\.com|google-analytics\.com|plausible\.io|posthog\.com|mixpanel\.com|segment\.io|clarity\.ms|hotjar\.com|sentry\.io|va\.vercel-scripts\.com|cloudflareinsights\.com)",
            re.IGNORECASE,
        ),
        "Known third-party analytics or telemetry endpoint referenced",
    ),
    (
        "high",
        "external-script",
        re.compile(r"<script[^>]+src\s*=\s*['\"]https?://", re.IGNORECASE),
        "External runtime <script> tag loads code from a remote host",
    ),
    (
        "high",
        "external-font",
        re.compile(
            r"(fonts\.googleapis\.com|fonts\.gstatic\.com|use\.typekit\.net|@import\s+url\(['\"]?https?://)",
            re.IGNORECASE,
        ),
        "External font or stylesheet CDN referenced at runtime",
    ),
    (
        "high",
        "network-call",
        re.compile(
            r"\b(fetch\s*\(|new\s+XMLHttpRequest\s*\(|navigator\.sendBeacon\s*\(|new\s+WebSocket\s*\(|new\s+EventSource\s*\()",
        ),
        "Client-side runtime network API call detected",
    ),
    (
        "medium",
        "external-asset",
        re.compile(
            r"(<(?:img|iframe|link)\b[^>]*(?:src|href)\s*=\s*['\"]https?://|(?<!new\s)\burl\(\s*['\"]?https?://)",
            re.IGNORECASE,
        ),
        "Remote asset or stylesheet URL may auto-fetch on render",
    ),
    (
        "medium",
        "storage-cookie",
        re.compile(r"\bdocument\.cookie\b"),
        "Direct document.cookie access detected",
    ),
]


def is_allowed(line: str, allow_domains: list[str]) -> bool:
    if not allow_domains:
        return False
    lower = line.lower()
    return any(domain.lower() in lower for domain in allow_domains)


def scan_package_json(root: Path) -> list[dict]:
    findings: list[dict] = []
    pkg_path = root / "package.json"
    if not pkg_path.is_file():
        return findings
    try:
        data = json.loads(pkg_path.read_text(encoding="utf-8"))
    except Exception:
        return findings

    for section in ("dependencies", "devDependencies"):
        deps = data.get(section, {})
        if not isinstance(deps, dict):
            continue
        for pkg_name in deps:
            if pkg_name in ANALYTICS_PACKAGES:
                findings.append(
                    {
                        "severity": "high",
                        "category": "telemetry-dependency",
                        "file": "package.json",
                        "line": 1,
                        "message": f"Analytics/telemetry package '{pkg_name}' listed in {section}",
                        "snippet": f'"{pkg_name}": "{deps[pkg_name]}"',
                    }
                )
    return findings


def scan_repo(root: Path, allow_domains: list[str]) -> dict:
    findings = scan_package_json(root)
    files_scanned = 0

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            if fpath.suffix.lower() not in CODE_EXTS:
                continue
            files_scanned += 1
            rel = fpath.relative_to(root).as_posix()
            try:
                text = fpath.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue

            for lineno, line in enumerate(text.splitlines(), start=1):
                stripped = line.strip()
                if not stripped:
                    continue
                for severity, category, pattern, message in RULES:
                    if pattern.search(line):
                        if category == "external-asset" and is_allowed(line, allow_domains):
                            continue
                        findings.append(
                            {
                                "severity": severity,
                                "category": category,
                                "file": rel,
                                "line": lineno,
                                "message": message,
                                "snippet": stripped[:160],
                            }
                        )

    high_count = sum(1 for f in findings if f["severity"] == "high")
    med_count = sum(1 for f in findings if f["severity"] == "medium")
    verdict = "PASS" if high_count == 0 and med_count == 0 else ("PASS_WITH_NOTES" if high_count == 0 else "FAIL")

    return {
        "root": str(root.resolve()),
        "files_scanned": files_scanned,
        "summary": {
            "high": high_count,
            "medium": med_count,
            "verdict": verdict,
        },
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit a web repo for client-side privacy and zero telemetry.")
    parser.add_argument("target", nargs="?", default=".", help="Path to web project root")
    parser.add_argument("--allow-domain", action="append", default=[], help="Own domain to allow for static assets")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    root = Path(args.target)
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    report = scan_repo(root, args.allow_domain)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        print(f"Client-Side Privacy Audit: {s['verdict']}")
        print(f"Scanned {report['files_scanned']} files | High: {s['high']} | Medium: {s['medium']}")
        for item in report["findings"]:
            print(f"  [{item['severity'].upper()}] {item['file']}:{item['line']} ({item['category']}) - {item['message']}")
            print(f"      {item['snippet']}")
    return 0 if report["summary"]["high"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
