---
name: home-tech-triage
description: >-
  Structured, calm troubleshooting playbook and safe read-only diagnostic script for
  everyday home and small-office tech issues: slow or dropping Wi-Fi, DNS failures,
  "connected without internet", printer/device discovery problems, and full disks.
  Use when diagnosing local network or computer issues and producing clear, jargon-free
  step-by-step instructions.
---

# Home Tech Triage

Use this skill to isolate everyday Wi-Fi, DNS, internet, and computer issues methodically — without overwhelming non-technical users with jargon or risky system changes.

## Principles

1. **Read-only first:** Always gather facts (DNS resolution, local IP, disk free space, OS info) before suggesting changes, resets, or reinstalls.
2. **Isolate the layer in order:**
   - **Layer 1 — Single device vs. whole home?** (Does a phone on the same Wi-Fi also fail?)
   - **Layer 2 — Local Wi-Fi / LAN vs. Internet?** (Can you reach the router/gateway, or is Wi-Fi dropping?)
   - **Layer 3 — DNS vs. Raw IP connectivity?** (IP works while domain names fail → DNS issue.)
   - **Layer 4 — App / browser vs. OS?** (One website/app fails vs. everything.)
3. **Plain English output:** Summarize the most likely cause in one sentence, then give **at most 3 concrete next steps** in numbered order.

## Workflow

1. **Run the safe read-only diagnostic script** (when working directly on the affected machine):

   ```bash
   python3 scripts/net_triage.py --json
   ```

   Pass `--offline` if you only want local host, OS, and disk checks without DNS or TCP probes.

2. **Match symptoms to targeted playbooks** in [references/symptom-playbooks.md](./references/symptom-playbooks.md).

3. **Present the triage summary cleanly:**
   - **What we checked** (2–3 concise facts — e.g., local IP, DNS status, free disk space)
   - **Most likely cause** (plain English, no acronyms left unexplained)
   - **Try these steps in order** (1 → 2 → 3, stopping as soon as it's fixed)
   - **When to escalate** (e.g., ISP outage check or hardware replacement sign)
