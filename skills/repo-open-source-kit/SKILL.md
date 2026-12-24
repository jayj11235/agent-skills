---
name: repo-open-source-kit
description: >-
  Audits a local or private repository before open-sourcing it: detects leaked secrets,
  internal network paths (UNC/drive mappings), personal emails, private hostnames,
  missing LICENSE/.gitignore files, and git-history sensitivity, then helps prepare a
  clean public README and release checklist. Use when preparing a private project for a
  public GitHub release or sanitizing a repo before sharing code.
---

# Repo Open-Source Readiness Kit

Use this skill before turning a private repository public or copying internal code into an open-source repo.

## Workflow

1. **Run the deterministic sanitizer scan** on the repository root:

   ```bash
   python3 scripts/sanitize_scan.py <target-dir> --json
   ```

   Optionally pass `--scan-git-log` to also inspect recent commit messages and author emails in git history.

2. **Review findings by category:**
   - **`secret` (Critical):** Private keys, AWS/GitHub/OpenAI/Stripe tokens, Bearer tokens, or `.env` files present in the tree. **Never** publish with active secrets; rotate any key that ever entered git history.
   - **`internal-path` (High):** Windows UNC shares (`\\server\share`), mapped network drives (`W:\...`), or local user home paths (`/Users/<name>/`, `C:\Users\<name>\`, `/home/<name>/`). Replace with configurable env vars, CLI flags, or generic placeholders.
   - **`private-network` (High):** RFC1918 private IPs (`10.x`, `192.168.x`, `172.16-31.x`) or internal hostnames (`.corp`, `.local`, `.internal`, `.lan`).
   - **`email` (Medium):** Verify whether each email is an intentional public contact address (e.g., `hello@example.com`) or a personal/work email that should be removed.
   - **`hygiene` (Medium):** Missing `README.md`, `LICENSE`, or `.gitignore`, or tracked `.env` / build artifact files.

3. **Check git history before flipping visibility:**
   - Remember: deleting a secret or internal filename in the latest commit does **not** remove it from older git commits.
   - If sensitive data exists in past commits, recommend starting a clean public repo with a fresh initial commit (or rewriting history with `git filter-repo` before pushing) rather than flipping the private repo's visibility directly.

4. **Polish public metadata (only after user approval for any edits):**
   - Ensure `README.md` covers: 1-sentence purpose, live link (if any), quick start (`install` / `run`), and license.
   - Confirm `LICENSE` matches the user's preferred license (e.g., MIT) and `.gitignore` excludes local caches, `.env*`, and OS files.
   - Re-run `python3 scripts/sanitize_scan.py <target-dir>` to confirm a clean pass.
