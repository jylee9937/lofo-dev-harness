---
name: init
description: Set up or refresh lofo-dev-harness in the current project. Asks the user one question at a time (doc language, mode, framework, database, hosting, design system, gate commands, integrations, issue-first workflow, stage gate, CI review, Codex), writes .harness/config.json, then generates the AGENTS.md harness block, CLAUDE.md and the dev-harness doc. Use for "set up the harness", "install the harness in this project", "하네스 설치", "하네스 세팅", "하네스 초기화", or after .harness/config.json was edited by hand.
argument-hint: "[--refresh]"
---

# init

Sets up lofo-dev-harness in the current project, or refreshes the files it generates.

Talk to the user in their language. Once `.harness/config.json` exists, use its `language`.

## 0. Preconditions

- Work from the project root: `git rev-parse --show-toplevel`. If this is not a git repository, ask whether to run `git init`; do not run it without a yes.
- `python3 --version` must succeed. If it fails, stop and tell the user Python 3 is required.
- The renderer is `${CLAUDE_PLUGIN_ROOT}/scripts/render.py`.

## 1. Refresh or set up

- `.harness/config.json` exists and the argument is `--refresh`: go to step 5.
- It exists without `--refresh`: ask one question. Options: refresh from the current config (Recommended), or go through the questions again with the current values as the recommended options.
- It does not exist: continue.

## 2. Detect before asking

Look at the project first. Detected values become the recommended option of each question.

| Signal | Suggests |
|---|---|
| `next` in `package.json` dependencies | framework `nextjs` |
| `vite` in `package.json` dependencies, and no `next` | framework `vite` |
| `pnpm-lock.yaml` / `package-lock.json` / `yarn.lock` / `bun.lock` or `bun.lockb` | packageManager |
| `supabase/` directory or an `@supabase/*` dependency | db `supabase` |
| `firebase.json`, `.firebaserc` or a `firebase` / `firebase-admin` dependency | db `firebase` |
| `prisma/`, `drizzle.config.*`, or a `pg` / `postgres` dependency | db `postgres` |
| `vercel.json` or `.vercel/` | hosting `vercel` |
| `app.yaml`, `cloudbuild.yaml`, `Dockerfile` with Cloud Run notes | hosting `gcp` |
| `serverless.yml`, `cdk.json`, `amplify/`, `template.yaml` | hosting `aws` |
| `@astryxdesign/core` dependency | design system `astryx` |
| `components.json`, or `class-variance-authority` with Radix, Base UI or React Aria | design system `shadcn` |
| `@mui/material`, `@mantine/core`, `@chakra-ui/react`, `@heroui/react`, `antd` | design system `other` (keep it) |
| `react` and `tailwindcss` versions, UI files beyond the framework starter | design system recommendation (step 3, question 6) |
| `package.json` scripts (`lint`, `typecheck`, `test`, `build`, `check:*`) | gate commands |
| `playwright.config.*` and an e2e script | e2e command |
| `codex --version` succeeds | Codex available |
| `model` and `model_reasoning_effort` in `~/.codex/config.toml` | Codex model and effort |
| existing `AGENTS.md` / `CLAUDE.md` | rules to keep (step 6) |

An empty project (no `package.json`) is fine: recommend the user's likely stack and say nothing was detected.

## 3. Interview: one question per AskUserQuestion call

- Exactly one question per call. Wait for the answer before asking the next.
- The recommended option goes first, labelled "(Recommended)" (in Korean, "(추천)"). Normally that is the detected value.
- Each question stands alone: say what it decides and what you detected.
- A free-text answer ("Other") maps to the nearest schema value. If none fits, use `other` and keep the user's words for the summary.

Ask in this order:

1. **Doc language**: `ko` or `en`. Recommend the language the user writes in.
2. **Mode**:
   - collaborative: commits and PRs only on request (Recommended)
   - autonomous: unattended work in a time window
   Autonomous is not available in this version. Say so in its option description. If the user picks it anyway, ask for a timezone and use these defaults: window 00:00–08:00, wrap-up 07:50, decisions 09:00, stop at 95% weekly usage. Tell the user the generated rules follow collaborative mode until the module ships.
3. **Framework**: the detected one / Next.js / Vite / other. Next.js and Vite have presets; others get generic rules.
4. **Database and backend**: Supabase / Firebase / PostgreSQL (self-managed or another host) / none. Supabase and Firebase have presets in this version. The others get generic rules; say so.
5. **Server and deployment**: Vercel / Google Cloud / AWS / other. Only Vercel has a full preset; say so.
6. **Design system**: Astryx / shadcn/ui / keep the current library or another one / not now.
   - Recommend by situation, using the table in §2 of `${CLAUDE_PLUGIN_ROOT}/skills/design-system/SKILL.md`. In short:
     - a library already in use → keep it
     - React older than 19, or screens already built with Tailwind → shadcn/ui
     - a new or starter-only React 19 project → Astryx
   - Give the one-line reason with the recommended option. Say that Astryx is beta.
   - This only records the choice. Installing it, and picking the theme or preset, happen in `/lofo-dev-harness:design-system` after rendering (step 7).
7. **Gate commands**: propose a set built from the `package.json` scripts, in the order lint, typecheck, test, build, then `check:*`. The proposed set is the recommended option; adding or removing is "Other". Give each gate a short lowercase name. Then confirm the e2e command if one was found, or record that there is none.
8. **Integrations** (`multiSelect: true`): notes app (Obsidian or Notion), design tool (Figma or Pencil), gstack review skills, task app (TickTick or GitHub Issues). With a design tool, the flow files stay the screen source of truth until `/lofo-dev-harness:wireflow` asks to move it at the stage gate. If an existing project's guide already says the design tool is the source of truth, ask one question: set `"designSource": "tool"` now (Recommended) / keep the flow files. If a notes app is chosen and the user gives a vault or workspace path, that path is personal. It goes in `.harness/config.local.json` as `"notesPath"`, never in `config.json`.
9. **Issue-first workflow**: on / off. Recommend on when the project is a GitHub repository and `gh auth status` succeeds; otherwise recommend off and say why. On means: every task starts as a repository issue (one issue per PR, a stage checklist, status labels and progress comments), big work is an epic with sub-issues, the branch carries the issue number, the PR body says `Closes #n`, and a hook blocks `gh pr create` without an issue reference. Write `"workflow": {"issueFirst": true}`.
10. **Stage gate**: on / off. Recommend on when the project has screens (a web or app framework, or a design tool in question 8). On means: on `feat` and `design` branches a hook blocks screen edits before the design is approved, PRs without a comparison with the design, and merges or deploys with differences left or a security GO missing; `fix` and `chore` are not affected. Add `"stageGate": true` to `workflow`. If screens are not `.tsx`, `.vue`, `.css` or similar files, also set `workflow.screenCode` to path patterns that match them.
    If gstack was chosen in question 8, also ask in the same step for the **gstack gate**: on (Recommended) / off. On means: a hook blocks code edits on `feat` and `design` branches before `/autoplan` is approved, and PRs whose current code `/review` has not seen; `fix` and `chore` need `/review` only. Add `"gstackGate": true` to `workflow`.
11. **CI review**: on / off. Ask only when the project is a GitHub repository. Recommend off when the user has not asked for it, and say why: every PR and push uses their Claude subscription or API credit and GitHub Actions minutes. On means: `.github/workflows/claude-review.yml` has Claude review the last commit of every PR, and the `claude-review` check fails unless the verdict is GO. Write `"ciReview": {"enabled": true}`.
12. **Codex**: use Codex (Recommended when `codex` is installed) / do not use Codex. If used, ask for the model next: the value from `~/.codex/config.toml` is the recommended option. Then ask for effort: `xhigh` (Recommended) / `high`. Fallback order defaults to `["opus", "sonnet", "haiku"]`.

These are not asked. Mention them in the summary so the user can change them:
- QA port 3100
- viewports 390, 768, 1440
- docs paths, including the wireflow folder `docs.flows` (`design/flows`), and `handoffMaxKb` 40
- design system doc: `designSystem.doc` = `design/system.md`
- `security`:
  - `reviewsDir` = `docs/security/reviews`
  - `decisions` = `docs/security/decisions.md`
  - `auditLevel` = `high`
  - `substitute` = `allow`: when Codex cannot review, an independent Claude reviewer's GO counts; the PR says so and Codex re-reviews once it is available. Say this in one line, and mention `hold` (merge waits for Codex or the user's approval) for projects that want the stricter rule.
- `codexRouting`: copy it from `${CLAUDE_PLUGIN_ROOT}/examples/nextjs-supabase-vercel.config.json` for Next.js. Otherwise leave it out, and the hook uses its built-in defaults.

## 4. Write the config

- Write `.harness/config.json` with these fields first, then the answers:
  - `"$schema": "https://raw.githubusercontent.com/jylee9937/lofo-dev-harness/main/schemas/harness-config.schema.json"`
  - `"version": 1`
- Reference examples are in `${CLAUDE_PLUGIN_ROOT}/examples/`. The schema is `${CLAUDE_PLUGIN_ROOT}/schemas/harness-config.schema.json`.
- Write the design system answer as `"designSystem": {"library": "astryx" | "shadcn" | "other" | "none"}`. Add `"name"` for `other`. Theme and preset are added later by the design-system skill.
- If a notes path was given, write `.harness/config.local.json` containing `{"notesPath": "<path>"}`.
- Show the user a short summary of the config before rendering.

## 5. Render

```bash
python3 "${CLAUDE_PLUGIN_ROOT}/scripts/render.py" --project "$(git rev-parse --show-toplevel)"
```

The output lists each file as `created`, `updated`, `inserted` or `unchanged`.
- Validation errors: fix the config and run it again. If the fix is a choice, ask the user.
- Marker errors: tell the user which file to fix. Do not rewrite it yourself.

The renderer only touches text between `<!-- lofo-dev-harness:start -->` and `<!-- lofo-dev-harness:end -->`, an `@AGENTS.md` line in `CLAUDE.md`, the harness lines in `.gitignore`, and, with `ciReview` on, the whole of `.github/workflows/claude-review.yml`. If a workflow with that name exists and the harness did not make it, the renderer stops: ask the user whether to rename theirs or leave the CI review off.

## 6. Overlapping rules

If `AGENTS.md`, `CLAUDE.md` or `docs/` already had harness rules, list each overlap with the new block and ask whether to remove the old version. Look for:
- another `*:HARNESS:START` block
- model routing sections
- hardcoded model names
- gate command lists

Never delete anything without a yes.

## 7. Report

- Files written, with their status.
- Config summary: stack, design system, mode, issue-first workflow, stage gate, Codex model and effort, gates, e2e.
- Defaults you applied, and which parts are generic because no preset exists yet.
- Next step:
  - If the design system is Astryx or shadcn/ui and it is not installed yet, offer to run `/lofo-dev-harness:design-system` now.
  - Otherwise: `/lofo-dev-harness:start-task <task>`.
- With the CI review on, what the user still has to do: add one repository secret (`CLAUDE_CODE_OAUTH_TOKEN` from `claude setup-token`, or `ANTHROPIC_API_KEY`), watch the results for a few days, then make `claude-review` a required check on the default branch. Never ask for the secret's value, and do not change branch protection yourself.
- Do not commit. Offer to commit the generated files on a branch.
