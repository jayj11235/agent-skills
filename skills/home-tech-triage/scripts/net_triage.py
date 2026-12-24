#!/usr/bin/env python3
"""Safe, read-only local host, disk, DNS, and basic TCP reachability diagnostics (Python 3 stdlib only)."""
from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import socket
import time


def check_disk(path: str) -> dict:
    try:
        usage = shutil.disk_usage(path)
        free_pct = round((usage.free / usage.total) * 100, 1) if usage.total else 0.0
        return {
            "path": path,
            "total_gb": round(usage.total / (1024**3), 1),
            "free_gb": round(usage.free / (1024**3), 1),
            "free_percent": free_pct,
            "low_space_warning": free_pct < 12.0,
        }
    except OSError as exc:
        return {"path": path, "error": str(exc)}


def check_dns(hostname: str) -> dict:
    start = time.monotonic()
    try:
        infos = socket.getaddrinfo(hostname, 443, type=socket.SOCK_STREAM)
        addrs = sorted({info[4][0] for info in infos})
        return {
            "host": hostname,
            "ok": True,
            "latency_ms": round((time.monotonic() - start) * 1000, 1),
            "addresses": addrs[:4],
        }
    except OSError as exc:
        return {
            "host": hostname,
            "ok": False,
            "latency_ms": round((time.monotonic() - start) * 1000, 1),
            "error": str(exc),
        }


def check_tcp(host: str, port: int, timeout: float = 2.5) -> dict:
    start = time.monotonic()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return {
                "target": f"{host}:{port}",
                "ok": True,
                "latency_ms": round((time.monotonic() - start) * 1000, 1),
            }
    except OSError as exc:
        return {
            "target": f"{host}:{port}",
            "ok": False,
            "latency_ms": round((time.monotonic() - start) * 1000, 1),
            "error": str(exc),
        }


def get_local_ip() -> str:
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("1.1.1.1", 80))
            return s.getsockname()[0]
    except OSError:
        return "unavailable"


def main() -> int:
    parser = argparse.ArgumentParser(description="Run safe, read-only local tech triage diagnostics.")
    parser.add_argument("--offline", action="store_true", help="Skip DNS and TCP connectivity probes")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    disk_root = os.path.abspath(os.sep)
    report: dict = {
        "system": {
            "os": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
            "python": platform.python_version(),
        },
        "disk": check_disk(disk_root),
        "network": {
            "local_ip": get_local_ip(),
            "offline_mode": args.offline,
        },
    }

    if not args.offline:
        report["network"]["dns"] = [
            check_dns("example.com"),
            check_dns("cloudflare.com"),
        ]
        report["network"]["tcp"] = [
            check_tcp("1.1.1.1", 443),
            check_tcp("8.8.8.8", 443),
        ]

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        sys_info = report["system"]
        disk = report["disk"]
        print(f"System: {sys_info['os']} {sys_info['release']} ({sys_info['machine']})")
        if "free_gb" in disk:
            warn = " [LOW SPACE]" if disk["low_space_warning"] else ""
            print(f"Disk ({disk['path']}): {disk['free_gb']} GB free of {disk['total_gb']} GB ({disk['free_percent']}%){warn}")
        print(f"Local IP: {report['network']['local_ip']}")
        if not args.offline:
            for d in report["network"]["dns"]:
                status = f"OK ({d['latency_ms']} ms)" if d["ok"] else f"FAIL ({d.get('error', '')})"
                print(f"DNS {d['host']}: {status}")
            for t in report["network"]["tcp"]:
                status = f"OK ({t['latency_ms']} ms)" if t["ok"] else f"FAIL ({t.get('error', '')})"
                print(f"TCP {t['target']}: {status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
