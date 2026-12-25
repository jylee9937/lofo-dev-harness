# lofo-dev-harness

A reusable development harness for building software with **Claude Code as the orchestrator** and **Codex as the implementation and review worker**.

It is distilled from the harnesses of three production side projects. The main goal is to stop copied rules, hooks, skills and scripts from drifting apart across projects.

> **Status: v0.8.** Usable for collaborative-mode projects. It includes design system setup (Astryx or shadcn/ui), wireflow-based screen design and UX review, a security gate, `correct` for mistakes that keep coming back, an issue-first workflow, and rules for deploys and live operations learned from the first service built with it. Next.js, Vite, Supabase, Firebase and Vercel have presets. Other stacks get generic rules. Autonomous mode, the QA module and more presets are next; see [`docs/design.ko.md`](docs/design.ko.md) (Korean). [한국어 README](README.md)

## Install

In Claude Code 2.1.275 or later:

```
/plugin install lofo-dev-harness --marketplace jylee9937/lofo-dev-harness
```

Older versions:

```
/plugin marketplace add jylee9937/lofo-dev-harness
/plugin install lofo-dev-harness@lofo-dev-harness
```

**Requirements:**
- Claude Code, git and Python 3.8 or later (standard library only)
- Optional:
  - the [Codex CLI](https://github.com/openai/codex) or the Codex plugin for Claude Code
  - the GitHub CLI (`gh`) for PRs

## Use

| Command | What it does |
|---|---|
| `/lofo-dev-harness:init` | Asks one question at a time: doc language, mode, framework, database, hosting, design system, gate commands, integrations and Codex model. Writes `.harness/config.json`, then generates the harness files. Run it again with `--refresh` after editing the config. |
| `/lofo-dev-harness:start-task <task>` | Checks for uncommitted work, updates the default branch, proposes and creates a branch (in an issue-first project, after picking or creating the issue, with its number in the branch name), loads the harness, and tells you which process stage the task starts at. |
| `/lofo-dev-harness:codex-delegate <task>` | Sends implementation, review or diagnosis to Codex with the configured model and effort. Then it collects the real result, checks the diff and runs the gates. |
| `/lofo-dev-harness:security-gate [--launch]` | For changes to auth, permissions, money, secrets, personal data, uploads, webhooks or permission migrations. Runs automated checks and the checklist, gets an independent read-only review (Codex first) ending in GO or NO-GO, and records it. Nothing merges before GO. |
| `/lofo-dev-harness:design-system [astryx\|shadcn\|other]` | Recommends a design system for the project, installs it with the library's own CLI, connects it to Claude and Codex through `AGENTS.md`, writes `design/system.md`, and adds the design system rules to the harness docs. |
| `/lofo-dev-harness:wireflow [flow]` | Turns requirements into a wireflow and checks it for structural problems. It then runs a UX review, renders a review board, and mirrors the screens and review marks into Figma, Pencil or any other design tool. |
| `/lofo-dev-harness:correct [focus]` | Finds mistakes that keep coming back in the repository and lets you pick one to stop. It checks whether the existing guards really catch each mistake (past, present and variant tests), then builds the guard you pick at the strongest level that works (structure, types, lint, test, docs) and proves it with the same tests, kept as test cases. You start it; Claude never runs it on its own. |

`PreToolUse` hooks remind Claude of the harness rules at the moment they apply. Only the two marked "blocks" block; the others only remind. They stay silent in projects without `.harness/config.json`.
- **Codex first**, before editing a source file when Codex is enabled. Small edits (20 lines or fewer) skip it unless the path is backend-sensitive, where the reminder is stronger.
- **Security gate**, before editing a security-sensitive path, whether or not Codex is enabled.
- Each of these two shows once per file per session.
- **Ask first**, before `git commit`, `git push`, `gh pr create|merge` or a deploy (`vercel --prod`, `firebase deploy`, `supabase db push`, `gcloud … deploy`): these happen only when the user asks. Before `gh pr create` it also names the PR body format for each type.
- **Issue first** (blocks): with the issue-first workflow on (`workflow.issueFirst`), `gh pr create` without `Closes #n` or `Refs #n` in the body is blocked. It covers PRs that Claude creates, not those made by Codex or people.
- **Stage gate** (blocks): with `workflow.stageGate` on, `feat` and `design` work cannot edit screen code before the design is approved, open a PR without a design comparison, or merge or deploy with differences left or a security GO missing. See [Stage gate](#stage-gate-workflowstagegate).
- The hooks look only at commands that actually run. A command name that merely appears in a PR body or an issue comment does not count.

### Security gate (`security-gate`)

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
- **Checklist**: [`skills/security-gate/references/checklist.md`](skills/security-gate/references/checklist.md) always starts with five essentials:
  1. server-side input validation against SQL injection
  2. login attempt limits against brute force
  3. password hashing
  4. upload type and size limits
  5. dependency audit
- **When Codex cannot review** (default `security.substitute: allow`), an independent Claude reviewer stands in without being told the author's conclusion. Its GO counts, the PR says Claude reviewed instead of Codex, and Codex re-reviews the same prompt once it is available. With `hold`, that GO is only provisional and merge waits for a Codex GO or the user's explicit approval.
- **Accepted false positives** are silenced in place with `// security-ok: <rule> <reason>`.

### Design system (`design-system`)

Start a project on a real design system in a few minutes, so screens built by Claude and Codex share one look.

| | [Astryx](https://astryx.atmeta.com/) | [shadcn/ui](https://ui.shadcn.com/) |
|---|---|---|
| What it is | Meta's open source React design system (MIT). Ready themes, page templates, and a CLI built for coding agents. Beta (0.x) | Components copied into your project, on Tailwind (MIT). Presets, MCP and an official skill. Stable |
| Recommended when | A new or starter-only React 19 project | Screens already built with Tailwind, React older than 19, or stability first |

- **Recommendation by situation**: a library already in use is kept, and nothing is migrated unless you ask. Other libraries (MUI, Mantine, Chakra UI and others) are recorded as `other` and get generic rules.
- **Install with the library's own CLI**, after showing you the plan:
  - Astryx: core and CLI pinned to an exact version, agent docs in `AGENTS.md`, a theme, then the layer-ordered global CSS and `<Theme>`, a browser support decision (older Safari places menus and tooltips without CSS anchor positioning), then `astryx doctor`
  - shadcn/ui: `shadcn init` with the template, base and preset passed as flags, then the preset code is recorded
- **One copy of the agent docs**: Astryx writes its block into `AGENTS.md` only (`--agent-docs-path AGENTS.md`), next to the harness block. `CLAUDE.md` imports it, so Claude and Codex read the same text.
- **Rules everywhere**:
  - `AGENTS.md` says to build screens from the design system's components and tokens, and to look a component up before writing a new one.
  - `docs/dev-harness.md` §5 carries the library's rules.
  - `design/system.md` records the version, theme, tokens, customizations and missing components.
- No user-level settings or hosted MCP servers are added unless you ask.

### Screen design and UX review (`wireflow`)

[![Wireflow review board: screens grouped by stage, a highlighted journey with numbered arrows, and the review panel for one screen](docs/images/wireflow-board.png)](docs/images/wireflow-board.png)

- **One source file per user goal**: `design/flows/<id>.flow.json`. It holds:
  - screens and their variants (empty, loading, error, success)
  - actions and scenarios
  - per-screen review marks: planning rationale, UX conditions, open decisions, UX issues (S1–S4) and change requests
  Screens the requirements do not ask for are marked *AI inferred*. Schema: [`schemas/flow.schema.json`](schemas/flow.schema.json). Example: [`examples/flows/study-group.flow.json`](examples/flows/study-group.flow.json).
- **`python3 scripts/flow.py check`** catches:
  - broken links and destinations not designed yet
  - unreachable screens and dead ends
  - loops with no way to finish
  - error screens without recovery, and missing empty or validation-error states
  - scenarios that do not match the arrows
- **`python3 scripts/flow.py build`** writes a single self-contained HTML board with no network or dependencies. On the board you can:
  - highlight a journey with numbered arrows
  - open a screen's marks
  - switch between wireframes and exported design images
  - write change requests per screen and copy them as one block for the AI
- **Design tools**: the same screens, numbers, arrows and marks are drawn in Figma or Pencil. For any other tool, exported screen images appear on the board.
- **Stage gate**: screen design passes when checks show no S1/S2, every decision is settled, and the user has reviewed the board.
- **Source of truth by stage**: the flow file leads until visual design starts. After the stage gate the skill asks whether to move the source of truth for how screens look to the design tool (`integrations.designSource: "tool"`). From then on a screen change goes design tool → flow file → code → check against the design. Urgent fixes during a live event may ship code first, with a handoff note to align the design afterwards.
- **Figma fonts**: Figma automation may not load a font installed only on your computer. Claude then draws with a fallback, and a small development plugin (`templates/figma/font-swap/`) switches the file back in the Figma desktop app.

### Working from issues (`workflow.issueFirst`)

The usual GitHub way of working: every task is an issue. Turn it on in init, or set `"workflow": {"issueFirst": true}`.

1. **One feature = one issue.** New work starts as an issue. `start-task` picks a matching open issue or creates one in the format for the type of work, and the branch name carries its number (`feat/12-…`).
   - `feat`: Goal · Decided · Done when · To do
   - `design`: What should look different · Decided · Done when · To do (What stays only when there is something)
   - `fix`: What happened · Steps to reproduce · Expected behavior · To do (Cause, Suggested fix and Split off only when there is something)
   - `chore`: Why it is needed · What to change · To do (What stays only when there is something)
   - The formats are in `templates/<language>/issue.md`. The harness does not create GitHub's web forms (`.github/ISSUE_TEMPLATE/`).
2. **Progress on the issue**: the body holds a checklist of only the stages the work needs (planning, screen design, visual design, technical design, development, QA, security gate, release). Each finished stage is checked and gets a comment with links. The issue list shows how far each task has come.
3. **The PR closes the issue**: the last PR says `Closes #n`, intermediate ones `Refs #n`. Merging closes the issue.
4. **Enforced**: a hook blocks creating a PR without an issue reference.

With the workflow on, creating issues and progress comments need no extra confirmation. Commits, pushes, PRs and merges still happen only when the user asks.

### When a bug comes in

A bug is classified before it is fixed. The question is "did we decide it should work this way?". This is the common practice of handling incidents, problems and changes separately, cut down for a small team.

| What was found | Where it goes |
|---|---|
| It does not work as decided | `fix`: reproduce and classify → contain it first (if urgent) → confirm the cause → fix → QA → security gate → release and check live |
| It works as decided, but the policy should change | a new issue in the `feat` order |
| It works as decided, but it should look different | a new issue in the `design` order |
| The data, a setting or how it was used is the problem | fix it after confirmation, or explain |

When a fix turns out to need a policy or design change, the bug's PR only brings back the decided behavior and the rest becomes a new issue. Claude classifies by these rules; no hook enforces it.

### Stage gate (`workflow.stageGate`)

Keeps new features and design changes from skipping steps. Turn it on in init, or set `"workflow": {"stageGate": true}`.

| When | Blocked if (`feat` and `design` branches) |
|---|---|
| Editing screen code | the design is not approved, or a change request opened it again |
| Creating a PR (drafts excepted) | there is no comparison of the current screen code with the design |
| Merging or deploying to production | differences from the design are left, or a needed security GO is missing |

- `fix` and `chore` are not blocked, and a feature that touches no screen code never meets the design stage.
- The record is `.harness/work/<branch>.json`, written by Claude with `scripts/stage.py`. Approving a design and skipping a stage both record the user's own words.
- When a message asks for a visual change after the design was approved, Claude is reminded to open the design again first.
- `workflow.screenCode` (a list of regular expressions) changes which files count as screen code.
- **In a repository without the harness**, copy the one file `scripts/stage.py` and add `python3 "$CLAUDE_PROJECT_DIR/<where you put it>/stage.py" hook --required --lang en` to `PreToolUse` (`Edit|Write|MultiEdit` and `Bash`) and `UserPromptSubmit` in `.claude/settings.json`. The security GO check also needs `security.py` next to it.
- **Limits**: the hook sees that a record exists, not that it is true. Screen code changed by Codex, people or shell commands is caught only when the PR is created. Merges on the GitHub website and `git merge` are not blocked.

### PR body formats

Each commit type has a set PR format (`templates/<language>/pr.md`), so why a change was made and how it was checked are always in the same place. Headings and text are in the project language.

| Type | Always | Only when there is something to say |
|---|---|---|
| `feat` | Why · What changed · Verification | Scope · Tradeoffs · Blast radius |
| `design` | Why · Changed screens · Design comparison · Verification | Scope · Blast radius |
| `fix` | Problem · Change · Verification | Scope · Blast radius |
| `chore` (also `docs`, `refactor`, `test`) | Why · What changed · Verification | Scope · Blast radius |

The formats go into `AGENTS.md` and dev-harness §3, and a hook repeats them right before a PR is created. They never block a PR. In a project that already uses the harness, update the plugin and run `/lofo-dev-harness:init --refresh` to update its docs.

### Repeated mistakes (`correct`)

Turn a mistake that keeps happening into something the repository prevents.

1. **Collect evidence**: bug records (found through the project's instructions, or by searching), reverts, fix commits, review comments and workaround comments. It reports what it read and what it could not.
2. **Group by cause**, not by symptom or folder. A mistake counts as repeated after two separate incidents.
3. **Test the guards that exist**: the guard must fail on the code before the fix (past), pass on the current code (present), and fail when the same mistake is put somewhere else (variant). A guard that passes all three means the mistake is already prevented. Tests run the lightest way that works: on the old file alone, then by undoing the fix in place in files you have not changed (restored right after), and in a temporary worktree only as a last resort.
4. **Choose the strongest prevention that works**: structure, then types, then a lint or CI check whose error names the fix, then a test, and docs only for judgment calls.
5. **Show at most three candidates and stop**, plus at most one high-harm mistake that happened only once. Nothing in the repository changes before you pick. It asks whether to record the candidates you did not pick as issues.
6. **Build the one you pick and prove it.** **One candidate = one issue = one commit = one PR**: it opens an issue for the pick (the mistake, evidence, the three test results, the chosen level), works on a branch named after it, and puts the guard, its test cases and the record updates in one commit with a `Closes #n` PR. It proves the guard with the same three tests. The past mistake and the variant stay as test cases of the new guard (lint rule cases, `@ts-expect-error` type tests, regression tests), so CI keeps proving it. Then it runs the gates, and the security gate when the change touches auth, permissions, money or personal data. Files it touched are restored; your own changes are left alone.

### What `init` generates

| File | Content |
|---|---|
| `.harness/config.json` | Single source for model names, gate commands, QA port and routing patterns. Commit it. |
| `AGENTS.md` | Harness block between `<!-- lofo-dev-harness:start -->` and `<!-- lofo-dev-harness:end -->`. Claude and Codex both read it. |
| `CLAUDE.md` | `@AGENTS.md` import. |
| `docs/dev-harness.md` | Roles, process, stack and design system rules, backend collaboration, gates, records, and deploys and operations (deploy order, live data edits, field feedback, wrap-up), as a managed block. |
| `.gitignore` | `.harness/config.local.json` and `.harness/local/` for machine-specific values. |

Re-rendering only rewrites text between the markers. Your own notes outside them are kept.

## Configuration

- Schema: [`schemas/harness-config.schema.json`](schemas/harness-config.schema.json)
- Examples: [collaborative, Next.js + Supabase + Vercel](examples/nextjs-supabase-vercel.config.json) and [autonomous](examples/autonomous.config.json)

Machine-specific values such as local paths never go in `config.json`. They belong in `.harness/config.local.json`, which is gitignored.

## Development

```bash
python3 -m unittest discover -s tests       # renderer, hook, wireflow, security and Figma plugin tests (the plugin test needs node)
claude plugin validate . --strict           # plugin and marketplace manifests
claude --plugin-dir .                       # try the plugin from a local checkout
```

## Acknowledgements

The wireflow review idea was inspired by [wireflow-review](https://github.com/JeongK7998/wireflow-review). The model, checker and board here are an independent implementation; no code was copied.

The `correct` skill was inspired by the `/correct` skill in [pstack](https://github.com/cursor/plugins/tree/main/pstack) (MIT, by Lauren Tan). The text here is written anew, and it adds the present and variant tests and the stop for the user's pick.

## License

[MIT](LICENSE)
