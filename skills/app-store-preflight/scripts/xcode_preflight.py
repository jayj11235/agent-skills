#!/usr/bin/env python3
"""Inspect an Xcode / Swift project for App Store Connect preflight readiness."""
from __future__ import annotations

import argparse
import json
import os
import plistlib
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", "DerivedData", ".build", "Pods", "Carthage", "node_modules"}

FRAMEWORK_USAGE_KEYS = {
    "HealthKit": ("NSHealthShareUsageDescription", "NSHealthUpdateUsageDescription"),
    "CoreLocation": ("NSLocationWhenInUseUsageDescription",),
    "AVFoundation": ("NSCameraUsageDescription", "NSMicrophoneUsageDescription"),
    "Photos": ("NSPhotoLibraryUsageDescription",),
    "Contacts": ("NSContactsUsageDescription",),
    "CoreBluetooth": ("NSBluetoothAlwaysUsageDescription",),
    "EventKit": ("NSCalendarsUsageDescription", "NSRemindersUsageDescription"),
}

REQUIRED_REASON_APIS: list[tuple[str, re.Pattern[str]]] = [
    ("NSPrivacyAccessedAPICategoryUserDefaults", re.compile(r"\b(UserDefaults|@AppStorage)\b")),
    ("NSPrivacyAccessedAPICategoryFileTimestamp", re.compile(r"\b(creationDate|contentModificationDate|fileModificationDate)\b")),
    ("NSPrivacyAccessedAPICategoryDiskSpace", re.compile(r"\b(volumeAvailableCapacity|systemFreeSize)\b")),
    ("NSPrivacyAccessedAPICategorySystemBootTime", re.compile(r"\b(systemUptime|mach_absolute_time)\b")),
]


def load_plist(path: Path) -> dict:
    try:
        with path.open("rb") as f:
            data = plistlib.load(f)
            return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def inspect_project(root: Path) -> dict:
    swift_files: list[Path] = []
    info_plists: list[Path] = []
    privacy_manifests: list[Path] = []
    entitlements: list[Path] = []
    app_icons: list[Path] = []
    pbxproj_files: list[Path] = []

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        cur = Path(dirpath)
        if cur.name == "AppIcon.appiconset":
            app_icons.append(cur)
        for fname in sorted(filenames):
            fpath = cur / fname
            if fname.endswith(".swift"):
                swift_files.append(fpath)
            elif fname == "Info.plist" or fname.endswith("-Info.plist"):
                info_plists.append(fpath)
            elif fname == "PrivacyInfo.xcprivacy":
                privacy_manifests.append(fpath)
            elif fname.endswith(".entitlements"):
                entitlements.append(fpath)
            elif fname == "project.pbxproj":
                pbxproj_files.append(fpath)

    imported_frameworks: set[str] = set()
    detected_reason_apis: set[str] = set()
    insecure_http_hits: list[dict] = []

    for sf in swift_files:
        text = sf.read_text(encoding="utf-8", errors="ignore")
        rel = sf.relative_to(root).as_posix()
        for match in re.finditer(r"^\s*import\s+([A-Za-z0-9_]+)", text, re.MULTILINE):
            imported_frameworks.add(match.group(1))
        for api_category, pattern in REQUIRED_REASON_APIS:
            if pattern.search(text):
                detected_reason_apis.add(api_category)
        for lineno, line in enumerate(text.splitlines(), start=1):
            if "http://" in line and "localhost" not in line and "127.0.0.1" not in line:
                insecure_http_hits.append({"file": rel, "line": lineno, "snippet": line.strip()[:120]})

    # Parse Info.plists and build settings for usage strings & export compliance
    plist_keys: dict[str, object] = {}
    ats_arbitrary = False
    for p in info_plists:
        data = load_plist(p)
        plist_keys.update(data)
        ats = data.get("NSAppTransportSecurity")
        if isinstance(ats, dict) and ats.get("NSAllowsArbitraryLoads") is True:
            ats_arbitrary = True

    pbx_text = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in pbxproj_files)
    declared_privacy_apis: set[str] = set()
    for pm in privacy_manifests:
        data = load_plist(pm)
        entries = data.get("NSPrivacyAccessedAPITypes", [])
        if isinstance(entries, list):
            for entry in entries:
                if isinstance(entry, dict) and isinstance(entry.get("NSPrivacyAccessedAPIType"), str):
                    declared_privacy_apis.add(entry["NSPrivacyAccessedAPIType"])

    findings: list[dict] = []

    if not swift_files and not pbxproj_files:
        findings.append(
            {
                "severity": "blocker",
                "check": "xcode-project",
                "message": "No Swift files or Xcode project.pbxproj found under target path.",
            }
        )

    if not app_icons:
        findings.append(
            {
                "severity": "warning",
                "check": "app-icon",
                "message": "No AppIcon.appiconset directory found.",
            }
        )

    if "ITSAppUsesNonExemptEncryption" not in plist_keys and "INFOPLIST_KEY_ITSAppUsesNonExemptEncryption" not in pbx_text:
        findings.append(
            {
                "severity": "warning",
                "check": "export-compliance",
                "message": "ITSAppUsesNonExemptEncryption is not set in Info.plist or build settings.",
            }
        )

    if ats_arbitrary:
        findings.append(
            {
                "severity": "blocker",
                "check": "ats",
                "message": "NSAllowsArbitraryLoads is enabled in Info.plist; App Review requires justification.",
            }
        )

    for hit in insecure_http_hits:
        findings.append(
            {
                "severity": "warning",
                "check": "http-url",
                "message": f"Plaintext http:// URL in {hit['file']}:{hit['line']} ({hit['snippet']})",
            }
        )

    for fw in sorted(imported_frameworks):
        if fw not in FRAMEWORK_USAGE_KEYS:
            continue
        expected_keys = FRAMEWORK_USAGE_KEYS[fw]
        has_any = any(
            k in plist_keys or f"INFOPLIST_KEY_{k}" in pbx_text for k in expected_keys
        )
        if not has_any:
            findings.append(
                {
                    "severity": "blocker",
                    "check": "usage-description",
                    "message": f"Framework '{fw}' is imported, but none of {', '.join(expected_keys)} was found in Info.plist or project.pbxproj.",
                }
            )

    missing_privacy = sorted(detected_reason_apis - declared_privacy_apis)
    if missing_privacy:
        findings.append(
            {
                "severity": "blocker",
                "check": "privacy-manifest",
                "message": f"Required Reason APIs detected in Swift code but missing from PrivacyInfo.xcprivacy: {', '.join(missing_privacy)}",
            }
        )

    blockers = sum(1 for f in findings if f["severity"] == "blocker")
    warnings = sum(1 for f in findings if f["severity"] == "warning")
    verdict = "PASS" if blockers == 0 and warnings == 0 else ("PASS_WITH_WARNINGS" if blockers == 0 else "NEEDS_FIXES")

    return {
        "root": str(root.resolve()),
        "inventory": {
            "swift_files": len(swift_files),
            "info_plists": [p.relative_to(root).as_posix() for p in info_plists],
            "privacy_manifests": [p.relative_to(root).as_posix() for p in privacy_manifests],
            "entitlements": [p.relative_to(root).as_posix() for p in entitlements],
            "app_icons": [p.relative_to(root).as_posix() for p in app_icons],
            "frameworks": sorted(imported_frameworks),
            "detected_required_reason_apis": sorted(detected_reason_apis),
        },
        "summary": {
            "blockers": blockers,
            "warnings": warnings,
            "verdict": verdict,
        },
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect an Xcode/Swift project for App Store readiness.")
    parser.add_argument("target", nargs="?", default=".", help="Path to Xcode project root")
    parser.add_argument("--json", action="store_true", help="Output structured JSON")
    args = parser.parse_args()

    root = Path(args.target)
    if not root.exists():
        print(f"Error: path does not exist: {root}", file=sys.stderr)
        return 2

    report = inspect_project(root)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        s = report["summary"]
        inv = report["inventory"]
        print(f"App Store Preflight: {s['verdict']}")
        print(
            f"Swift files: {inv['swift_files']} | Privacy manifests: {len(inv['privacy_manifests'])} | Blockers: {s['blockers']} | Warnings: {s['warnings']}"
        )
        for item in report["findings"]:
            print(f"  [{item['severity'].upper()}] ({item['check']}) {item['message']}")
    return 0 if report["summary"]["blockers"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
