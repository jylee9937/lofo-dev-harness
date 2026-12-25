# Security gate (`security-gate`)

[About the harness](../../README.en.md) · [한국어](README.md)

Checks changes to auth, permissions, money, secrets, personal data, uploads and webhooks with automated scans and an independent review. Nothing merges before GO.

The full procedure Claude follows is in [`SKILL.md`](SKILL.md).

- **`python3 scripts/security.py`** (stdlib only) has five commands:
  - `scope` decides whether a change is in scope. Prose and wireflow files (`.md`, `.txt`, `.flow.json`) count by path only, so a plan that mentions payments does not trigger the gate.
  - `scan` flags likely problems in changed files, or in everything with `--all`:
    - secrets and `.env` files in git, including a Supabase `service_role` key (anon keys are ignored)
    - SQL and Supabase filter injection
    - server entry points with no visible auth check or input validation
    - uploads without size or type limits, and login without attempt limits
    - fast hashes on passwords, unsigned webhooks
    - tables without RLS, `security definer` without `search_path`, and grants to `anon`
    Secret values are redacted in every output.
  - `audit` runs the npm or pnpm dependency audit against a threshold.
  - `prompt` writes the review brief.
  - `verdict` reads the reviewer's GO or NO-GO.
- **Checklist**: [`skills/security-gate/references/checklist.md`](references/checklist.md) always starts with five essentials:
  1. server-side input validation against SQL injection
  2. login attempt limits against brute force
  3. password hashing
  4. upload type and size limits
  5. dependency audit
- **When Codex cannot review** (default `security.substitute: allow`), an independent Claude reviewer stands in without being told the author's conclusion. Its GO counts, the PR says Claude reviewed instead of Codex, and Codex re-reviews the same prompt once it is available. With `hold`, that GO is only provisional and merge waits for a Codex GO or the user's explicit approval.
- **Accepted false positives** are silenced in place with `// security-ok: <rule> <reason>`.
