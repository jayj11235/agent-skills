# App Store Submission Checklist (iOS & watchOS)

## 1. Required Reason APIs (`PrivacyInfo.xcprivacy`)
Apple requires declaring reasons when app code (or embedded SDKs) accesses:
- `NSPrivacyAccessedAPICategoryUserDefaults` — e.g., `CA92.1` (access info from same app) or `1C8F.1` (App Group shared with Watch/Widget extensions)
- `NSPrivacyAccessedAPICategoryFileTimestamp` — e.g., `C617.1` (timestamps inside app container)
- `NSPrivacyAccessedAPICategoryDiskSpace` — e.g., `E174.1` (check space before writing)
- `NSPrivacyAccessedAPICategorySystemBootTime` — e.g., `35F9.1` (measure elapsed time inside app)

## 2. Common Rejection Traps
- **Vague usage strings:** HealthKit (`NSHealthShareUsageDescription`), Location, Camera, or Photo strings must name a concrete user-facing feature (e.g., *"Stride reads your daily step count to display progress toward your step goal on iPhone and Apple Watch."*).
- **Export compliance:** Set `ITSAppUsesNonExemptEncryption = false` in `Info.plist` if the app only uses standard Apple OS HTTPS/TLS encryption, avoiding manual TestFlight compliance prompts on every build.
- **HealthKit privacy policy:** Any app requesting HealthKit access must include a working public Privacy Policy URL in App Store Connect and confirm HealthKit data is never used for advertising or sold to third parties.
- **watchOS companion & widgets:** Verify Watch target bundle IDs strictly prefix the parent iOS bundle ID (`com.example.app.watchkitapp`), and include at least one Apple Watch screenshot if shipping a Watch app.
- **Demo/review notes:** If any feature requires permissions, hardware, or specific test steps, document a 2-sentence walkthrough in App Review Notes.

## 3. Public Web Pages Needed
Before clicking **Submit for Review**, ensure two clean public URLs exist (for example on your domain):
1. **Support URL** — contact email + brief FAQ/troubleshooting
2. **Privacy Policy URL** — clear statement of what data stays on-device vs. leaves the device
