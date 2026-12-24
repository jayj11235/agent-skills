---
name: client-side-audit
description: >-
  Audits a web project (HTML, CSS, JS, TS, Next.js, Vite, Astro) to verify whether it
  truly runs 100% client-side with zero third-party telemetry, external font/script CDNs,
  unexpected network calls, or tracking cookies. Use when the user asks to verify privacy
  claims, check for third-party requests, remove analytics or external CDNs, or audit a
  static/client-side web utility before publishing.
---

# Client-Side Privacy Audit

Use this skill to verify — with deterministic file scanning rather than guesswork — that a web app makes no silent third-party requests or telemetry calls.

## Workflow

1. **Run the deterministic scanner** against the target project root:

   ```bash
   python3 scripts/audit_client_side.py <target-dir> --json
   ```

   Pass `--allow-domain <domain>` for intentionally referenced own domains (for example, `--allow-domain jwforge.com` for canonical metadata URLs or outbound links).

2. **Triage every finding by severity and intent:**
   - **High (`telemetry`, `external-script`, `external-font`, `network-call`):** Actively initiates an outbound browser request (e.g., Google Analytics, Plausible, Google Fonts, CDN `<script>`/`<link>`, `fetch()`, `XMLHttpRequest`, `navigator.sendBeacon`, `WebSocket`, `next/font/google`).
   - **Medium (`external-asset`, `storage-cookie`):** Remote `<img>`/`<iframe>`/`url(https://...)` assets or `document.cookie` writes that could leak metadata or set tracking state.
   - **Info (`outbound-link`):** Standard `<a href="https://...">` navigation links, `metadataBase`, or `README` URLs — confirm they do not auto-fetch on page load.

3. **Distinguish benign patterns from real leaks:**
   - Outbound `<a>` links or static `metadataBase` / `repoUrl` constants do **not** trigger automatic network requests.
   - `next/font/google` fetches fonts during build and self-hosts them, whereas `<link href="https://fonts.googleapis.com/...">` sends every visitor's IP to Google at runtime — flag the distinction clearly.
   - Any runtime `fetch()`, `sendBeacon()`, third-party `<script>`, or remote CSS `@import` violates a strict "100% offline / zero network" claim unless gated behind explicit user consent.

4. **Propose concrete local replacements** for any real issues found:
   - External icon/CSS/JS CDN → bundle via npm or inline SVG.
   - Google Fonts `<link>` → system font stack or self-hosted `.woff2` in `public/fonts/`.
   - Analytics/error reporting SDK → remove or document transparently.

5. **Re-run the audit after fixes** to confirm zero high-severity findings remain, and summarize the verdict (`PASS`, `PASS WITH NOTES`, or `FAIL`) with exact file and line citations.
