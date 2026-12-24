---
name: app-store-preflight
description: >-
  Inspects an Xcode, iOS, or watchOS Swift project before App Store submission: checks
  Info.plist usage descriptions, PrivacyInfo.xcprivacy manifest coverage for Apple
  Required Reason APIs (UserDefaults, file timestamps, disk space), entitlements,
  AppIcon assets, HealthKit/WatchKit declarations, and HTTP ATS exceptions. Use when
  preparing an iOS/watchOS app for TestFlight or App Store Connect review, or drafting
  App Store privacy nutrition labels and support pages.
---

# App Store Preflight (iOS & watchOS)

Use this skill to catch common App Store Connect metadata and rejection issues before archiving and uploading a build.

## Workflow

1. **Run the deterministic Xcode/Swift scanner:**

   ```bash
   python3 scripts/xcode_preflight.py <project-dir> --json
   ```

2. **Review the script's findings against Apple's current requirements:**
   - **Privacy Manifest (`PrivacyInfo.xcprivacy`):** Verify that every detected Required Reason API (`UserDefaults`, `creationDate`/`modificationDate`, `volumeAvailableCapacity*`, `systemUptime`, `activeInputModes`) is declared in `NSPrivacyAccessedAPITypes` with an accurate reason code.
   - **Permission Usage Strings (`Info.plist`):** Confirm every imported sensitive framework (e.g., `HealthKit`, `CoreLocation`, `AVFoundation`, `UserNotifications`, `Contacts`, `Photos`) has a specific, plain-English `NS*UsageDescription` explaining *why* the app needs it (generic text like `"Needed by app"` is frequently rejected).
   - **Transport Security & URLs:** Flag any `NSAllowsArbitraryLoads = true` ATS override or `http://` endpoints.
   - **App Icons & Metadata:** Verify `AppIcon.appiconset` exists and `ITSAppUsesNonExemptEncryption` is explicitly set (avoids repeated export-compliance prompts on every TestFlight upload).

3. **Consult the detailed checklist** in [references/review-checklist.md](./references/review-checklist.md) for App Store Connect metadata, watchOS companion rules, and privacy nutrition-label mapping.

4. **Deliver a concise preflight report:**
   - **Blockers** (likely rejection or upload failure)
   - **Warnings** (missing `ITSAppUsesNonExemptEncryption`, weak usage strings, missing watch screenshots)
   - **Draft Privacy & Support Copy** (if requested): concise privacy-label answers based strictly on the detected frameworks and network calls.
