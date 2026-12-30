# Setup and configuration (`init`)

[About the harness](../../README.en.md) · [한국어](README.md)

Asks one question at a time and generates the harness files from the answers. Run it again with `--refresh` after editing the config or updating the plugin.

The full procedure Claude follows is in [`SKILL.md`](SKILL.md).

## Generated files

| File | Content |
|---|---|
| `.harness/config.json` | Single source for model names, gate commands, QA port and routing patterns. Commit it. |
| `AGENTS.md` | Harness block between `<!-- lofo-dev-harness:start -->` and `<!-- lofo-dev-harness:end -->`. Claude and Codex both read it. |
| `CLAUDE.md` | `@AGENTS.md` import. |
| `docs/dev-harness.md` | Roles, process, stack and design system rules, backend collaboration, gates, records, and deploys and operations (deploy order, live data edits, field feedback, wrap-up), as a managed block. |
| `.gitignore` | `.harness/config.local.json` and `.harness/local/` for machine-specific values. |
| `.github/workflows/claude-review.yml` | The [code review in CI](../../docs/workflow.en.md) that runs on every PR. Only with `ciReview` on; the whole file is managed. |

Re-rendering only rewrites text between the markers. Your own notes outside them are kept.

## Config file

- Schema: [`schemas/harness-config.schema.json`](../../schemas/harness-config.schema.json)
- Examples: [collaborative, Next.js + Supabase + Vercel](../../examples/nextjs-supabase-vercel.config.json) and [autonomous](../../examples/autonomous.config.json)

Machine-specific values such as local paths never go in `config.json`. They belong in `.harness/config.local.json`, which is gitignored.
