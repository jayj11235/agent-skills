# agent-skills

Curated, script-backed **Agent Skills** (`SKILL.md` + zero-dependency Python 3 scripts) compatible with Antigravity, Claude Code, Codex, Cursor, and other `SKILL.md`-compatible coding agents.

**Index:** [jwforge.com](https://jwforge.com)

## Included Skills

| Skill | Purpose | Script |
| :--- | :--- | :--- |
| [`client-side-audit`](./skills/client-side-audit/SKILL.md) | Verify a web repo is truly 100% client-side with zero third-party telemetry, external CDNs, or leaked keys | `scripts/audit_client_side.py` |
| [`repo-open-source-kit`](./skills/repo-open-source-kit/SKILL.md) | Audit a private project for internal paths, hostnames, emails, and secrets before making it public | `scripts/sanitize_scan.py` |
| [`app-store-preflight`](./skills/app-store-preflight/SKILL.md) | Inspect Xcode/Swift projects (`Info.plist`, `PrivacyInfo.xcprivacy`, entitlements) for App Store readiness | `scripts/xcode_preflight.py` |
| [`home-tech-triage`](./skills/home-tech-triage/SKILL.md) | Calm, plain-English diagnostic playbook + safe read-only local network and system checks | `scripts/net_triage.py` |

## Installation

### Option 1: Copy into a workspace or global skills folder

```bash
git clone https://github.com/jayj11235/agent-skills.git
```

Copy any skill directory (or all of `skills/*`) into your agent's skills root:

- **Antigravity (workspace):** `.agents/skills/<skill-name>/`
- **Antigravity (global):** `~/.gemini/config/skills/<skill-name>/`
- **Claude Code / Codex / Cursor:** copy `skills/<skill-name>/` into your configured skills directory

### Option 2: Run the helper scripts directly

Every script uses only the **Python 3 standard library** (no `pip install` required):

```bash
python3 skills/client-side-audit/scripts/audit_client_side.py /path/to/web-repo
python3 skills/repo-open-source-kit/scripts/sanitize_scan.py /path/to/repo
python3 skills/app-store-preflight/scripts/xcode_preflight.py /path/to/xcode-project
python3 skills/home-tech-triage/scripts/net_triage.py --json
```

## Design Principles

- **Deterministic scripts first:** Objective scanning and inspection live in plain Python scripts so the agent reports facts rather than guesses.
- **Zero external dependencies:** All scripts rely exclusively on Python 3 stdlib and run completely offline (except explicit connectivity checks in `home-tech-triage`).
- **Progressive disclosure:** Concise `SKILL.md` files with deep checklists split into `references/`.

## License

MIT
