# Development harness

> The source of truth for **how** this project is built. The summary is the harness block in `AGENTS.md`.
> Model names, gate commands and ports live only in `.harness/config.json`. To change them, edit the config and re-run `/lofo-dev-harness:init`.

## 0. At a glance

- Stack: {{framework_name}} · {{db_name}} · {{hosting_name}} · {{pm}}{{#ui}} · {{ui_name}}{{/ui}}
- Mode: {{mode_name}} (§4)
- One task = one branch = one PR.
- Backend work is explained first and decided together, then implemented (§6).
- Done means gates and e2e pass, not a manual check (§7).

## 1. Roles

{{#codex}}
| Who | Does |
|---|---|
| Codex | First-pass implementation, code review, bug diagnosis and root cause, backend drafts, migrations |
| Claude (main session) | Splitting work, running the process, final calls, frontend wiring and integration, verifying Codex output, explaining backend choices, records |
| Claude subagents | Delegated planning, requirements analysis, architecture and code review, code search |

Principle: send implementation, review and diagnosis to Codex first whenever Codex can do it. Claude decides what and why, then verifies, integrates and explains the result. Small mechanical edits (roughly 20 lines or fewer, no new logic) Claude does directly. The same goes for small urgent fixes while the service is live.

### Delegating to Codex

- Follow the `/lofo-dev-harness:codex-delegate` skill.
- Read the model and effort from `models.codex` in `.harness/config.json` and **pass them every time**. Without them Codex silently falls back to its global default model.
- Do not change the global Codex config (`~/.codex/config.toml`). Other projects share it.
- For diagnosis or review only, delegate read-only. After a write-mode run, check what changed with `git status` and `git log main..HEAD`.
- If Codex's final message is an empty "done", find the real result in the run log.
- When running the Codex CLI in the background, close its input (`< /dev/null`). Otherwise Codex waits for input to end and hangs.

### When Codex is unavailable

When Codex is rate-limited or missing, Claude continues instead of stopping. Order: {{fallback_chain}}.

- Hard calls such as architecture, security and access rules: the first model
- Repetitive or mechanical implementation, UI: the middle model
- Docs and commit message drafts: the last model
- When Codex cannot do a pre-merge review, do not wait and do not ask. Give a Claude subagent that did not write the change the diff and the rules, never the author's conclusion, and have it review. Write in the PR body that Claude reviewed instead of Codex, and why. The security gate follows §6.
{{/codex}}
{{^codex}}
This project does not use Codex. Claude implements as well. Model order: {{fallback_chain}}.

- Hard calls such as architecture, security and access rules: the first model
- Repetitive or mechanical implementation, UI: the middle model
- Docs and commit message drafts: the last model
{{/codex}}

## 2. Process

Pre-development artifacts go through **write → review → approve** before the next stage. Bug fixes and small changes that keep the look only go through stages 5–7.

| # | Stage | Artifact | Review |
|---|---|---|---|
| 1 | Planning and requirements | Requirements with acceptance criteria | Product and scope review |
| 2 | Screen design | Wireflow (`{{flows_dir}}/<flow>.flow.json`) and {{design_source}} | UX review (`/lofo-dev-harness:wireflow`), screen review |
| 3 | Technical design (when needed) | `docs/<feature>-tech-design.md` | Architecture review |
| 4 | Data consistency check | Schema and access rules checked against the real database | Migration diff, access rules tested for real |
| 5 | Development | Code on a work branch | — |
| 6 | QA | Gate and e2e results, code review | §7 |
| 7 | Release | PR merge and deploy | §3, §5, §9 |

How to review: {{#gstack}}gstack skills ({{#gstack_gate}}`/autoplan` before code, `/review` before a PR; one at a time: {{/gstack_gate}}plans `/plan-ceo-review`, screens `/plan-design-review`, tech `/plan-eng-review`).{{/gstack}}{{^gstack}}give Claude subagents analyst, architect and critic roles{{#codex}}, and get a second opinion from Codex{{/codex}}.{{/gstack}}

### Order by type of work

| Type | Order |
|---|---|
| New feature (`feat`) | planning → screen design → visual design → technical design → development → QA and design comparison → security gate → release |
| Bug (`fix`) | reproduce and classify → contain it first (if urgent) → confirm the cause → fix → QA → security gate → release and check live |
| Design change (`design`): looks only | update the design → the user's approval → code → design comparison → release |
| Design change (`design`): structure or navigation | screen design and UX review → design → the user's approval → code → design comparison → release |
| Fields or stored data change | same as a new feature |

- Leave out a stage the work does not need, with the reason.
- **A request to change a screen halfway through is a design change too.** Even in the middle of development, change the design first and get it approved again.
- A design change is finished only when the **main design screens match**, not just the draft that was approved. Carry an approved draft over to the main screens.
- When a bug fix would change a policy or how a screen looks, split that part off as a change request (see "When a bug comes in" below).

### When a bug comes in

**Classify it before fixing it.** The question is "did we decide it should work this way?". Look in the requirements, the flow files, the design and the product rules in `AGENTS.md`. If it is written nowhere, do not guess: ask the user.

| What you found | Kind | Where it goes |
|---|---|---|
| It does not work the way it was decided | Bug | the `fix` order |
| It works as decided, but the policy or rule should change | Change request | the new feature (`feat`) order. Settle the policy first, then change the code |
| It works as decided, but it should look different | Change request | the design change (`design`) order |
| The code is right; the data, a setting or how it was used is the problem | Not code | fix the data or setting after the user confirms, or explain. If the screen misled people, file a design change |

The `fix` order:

1. **Reproduce**: make the reported problem happen and judge how urgent it is. If it does not happen, write what was tried and what is still needed.
2. **If urgent, contain it first**: when people cannot use it now, or money, personal data or records are going wrong, stop the damage before the cause is fully known. Pick the smallest of rolling back the last deploy, turning the feature off or giving a workaround; the user confirms any deploy or rollback. Containing it does not finish the work: keep the issue open and go on to 3.
3. **Confirm the cause** with logs and real data. Call a guess a guess.
4. **Fix**: change only what brings back the decided behavior. Show that a test for this bug fails before the fix and passes after it.
5. **QA → security gate (when it applies) → release**: after the deploy, try the same steps on the live site. Repair data that was already saved wrong separately.
6. **If this bug has happened before**, build a guard with `/lofo-dev-harness:correct`.

**When the fix turns out to need a policy or design change, split it.** Stop, tell the user, and then:
- The bug's PR only brings back the behavior decided today.
- The policy or design change becomes a new issue and follows its own order. Each issue names the other's number.
- If the bug cannot be fixed without the change, keep the bug issue open, contain it as in 2 if needed, and close it with the change.
{{#stage_gate}}

### Stage gate

On `feat/…` and `design/…` branches a hook blocks the following. `fix` and `chore` are exempt.

| When | Blocked if |
|---|---|
| Editing screen code | the design is not approved, or a change request opened it again |
| Creating a PR (drafts excepted) | there is no comparison of the current screen code with the design |
| Merging or deploying to production | differences from the design are left, or a needed security GO is missing |

The record is `.harness/work/<branch>.json`, committed with the change. Do not edit it by hand; write it with the plugin's `scripts/stage.py` (the block message gives the full path).

- `pass plan|flow --evidence <doc>`, `pass design --evidence <design link> --quote "<the user's words>"`: a stage is approved
- `na plan|flow --reason <why>`: the work does not need the stage
- `reopen design|flow --reason <request>`: the user asked to change a screen. Later stages and the comparison open again
- `compare --evidence <pictures> --design-updated <main design screen>`: the screens match. With differences, `--left <difference>`
- `security --review <review result file>`: GO from the security gate
- `skip <stage> --reason <why> --quote "<the user's words>"`: when it is urgent and **the user allowed it**. Write what is left to align in the PR body and the handoff

The hook only sees that a record exists. Record only approvals and permissions the user really gave. Screen code changed by Codex or a shell command is not caught at that moment, only when the PR is created.
{{/stage_gate}}
{{#gstack_gate}}

### gstack gate

| When | Blocked if | Type of work |
|---|---|---|
| Editing code | there is no record of a finished and approved `/autoplan` | `feat` · `design` |
| Creating a PR (drafts excepted) | there is no record of a finished `/review`, or the code changed after it | all |

- The hook writes the record when a review runs to its end. Do not write it by hand. A review that was started and dropped does not count.
- An `/autoplan` that ran before the work branch was made counts for the one branch that edits code next.
- See where things stand with the plugin's `scripts/gstack_gate.py status` (the block message gives the full path).
- `skip autoplan|review --reason <why> --quote "<the user's words>"`: only when **the user allowed it**. Skipping `/review` covers only the current code.
{{/gstack_gate}}

### Screen design and UX review

- Design screens with `/lofo-dev-harness:wireflow`. It starts from flow files that turn requirements into screens, arrows and scenarios (`{{flows_dir}}/<flow>.flow.json`).
{{^tool_source}}
- For now the flow files are the source of truth for screen design.{{#design_tool}} Screens in {{design_name}} mirror them. Once a flow is approved and visual design starts in {{design_name}}, the source of truth for how screens look moves there (the wireflow skill asks, then sets `integrations.designSource` to `"tool"`).{{/design_tool}}
{{/tool_source}}
{{#tool_source}}
- **The source of truth for how screens look, are laid out and flow is {{design_name}}.** To change a screen, change it in {{design_name}} first, then align the flow file, then the code, and check the result against {{design_name}}. Bug fixes that do not change the look are exempt.
- The flow files are a working copy that follows {{design_name}}. Structure checks, the review board and review marks (decisions, issues, change requests) stay in the flow files.
- When it is urgent (a request during a live event, say), code may ship first with the user's OK. Note "design and flow files to align" in the handoff, and align them as soon as the rush is over.
{{/tool_source}}
- Each screen carries review marks: rationale, UX conditions, open decisions, UX issues (S1–S4) and change requests. Screens the requirements do not ask for are marked "AI inferred".
- `flow.py check` catches broken links, unreachable screens, dead ends and missing recovery paths. On the HTML board, highlight paths, collect change requests per screen and hand them to the AI.
- After a change to structure that spans screens, such as the app shell or navigation, run the UX review on the flow files again.
{{#ui}}
- Build screens from {{ui_name}} components. Once a flow is approved, pick the template and components for each screen, and note anything the design system lacks in `{{design_doc}}`.
{{/ui}}
{{^tool_source}}
- Design tool: {{design_mirror}}
{{/tool_source}}
- Passes when checks have no S1/S2, no S1/S2 UX issue is open, every decision is decided or deferred by agreement, and the user has reviewed the board.

### Required sections of a technical design doc

1. **Data model**: tables, columns, indexes, constraints, access rules (public read / owner only / staff), exposure, migration plan
2. **Server boundary and authorization**: where admin keys are used, server actions or route handlers, and what the guards cover
3. **API and queries**: public and admin queries, pagination, caching
4. **Code layout**: new modules and routes
5. **External services and compliance**: payments, personal data, consent
6. **Risks and alternatives**: trade-offs, MVP scope

## 3. One task = one PR

```
{{#issue_first}}create (or pick) the issue
  → {{/issue_first}}update main
  → work branch (feat/… · design/… · fix/… · refactor/… · chore/… · docs/…{{#issue_first}}, named with the issue number{{/issue_first}})
  → data consistency check → development
  → gates + e2e + code review
  → commit → PR{{#issue_first}} (Closes #n){{/issue_first}} → self-review
  → merge to main{{#issue_first}} (closes the issue){{/issue_first}} → update records (§8)
```
{{#issue_first}}

### Working from issues

- **One issue = one branch = one PR.** The unit to fix, merge and revert stays the same. When the work needs two or more PRs, split the issue and group the parts under an epic. New work starts as a repository issue, and its branch is named after it: `<type>/<number>-<summary>`. In Claude Code, `/lofo-dev-harness:start-task` picks or creates the issue. Write issues in English.
- **Epic**: one big piece of work that needs two or more issues. Do not make one for work a single issue finishes.
  - Title `epic: <the big work>`; body Goal → Decided → Done when → Issue order. Link the issues as GitHub sub-issues.
  - An epic has no branch or PR of its own. When all its issues are closed, check "Done when", show the user, and close it once the user confirms.
- **Issue body**: use the format for the type of work. `docs`, `refactor` and `test` use the `chore` format. The to-do is a checklist of only the stages this work needs (planning, screen design, visual design, technical design, development, QA, security gate, release).
  - `feat`: Goal → Decided → Done when → To do
  - `design`: What should look different → Decided → Done when → To do (What stays only when there is something, before To do)
  - `fix`: What happened → Steps to reproduce → Expected behavior → To do (Cause, Suggested fix and Split off only when there is something, before To do)
  - `chore`: Why it is needed → What to change → To do (What stays only when there is something, before To do)
  - When another issue must finish first, or the work may overlap with other issues, add "Before starting" before To do.
  - Call an unconfirmed cause a guess. Keep secrets, personal data and the details of an unfixed security hole out of public issues.
- **An issue that can be built**: add the `ready` label when all of these hold. If something is missing, settle that with the user first. Never add the label unchecked.
  1. "Done when" (for a `fix`, Expected behavior; for a `chore`, What to change) can be checked with a test or on screen.
  2. Nothing is left for the user to decide. If screens change, the design is approved.
  3. Every issue that must finish first is closed.
  4. It does not change the same files or DB tables as another `in progress` issue.
- **Status labels**: one at a time on an open issue. None while the plan or design is still being settled, and none on epics.
  - `ready`: can be built
  - `in progress`: being built
  - `needs decision`: cannot go on without the user's answer. Comment with one question and a recommended answer
  - `in review`: the PR is open and waits to be merged
- **Progress**: when a stage is done, check it and add a one-line comment with links to what it produced (requirements, flow board, technical design, PR). Write decisions under "Decided" as they are made; when blocked, comment with the reason and what is needed.
- **PR**: start the body with `Closes #n`. `Refs #n` is for the exception that has to be split into PRs, such as releasing the database first; write the reason on the issue. Never put an epic's number after `Closes`. Merging closes the issues linked with `Closes`. Without an issue reference, a hook blocks PR creation.
- In a project with this workflow on, creating issues, progress comments, checklist updates and labels need no extra confirmation. Commits, pushes, PRs and merges still happen only when the user asks.
{{/issue_first}}

### Writing the PR body

Write it in English, headings included, in the format for the commit type. `docs`, `refactor` and `test` use the `chore` format.

| Type | Always, in this order | Only when there is something to say (before "Verification") |
|---|---|---|
| `feat` | Why → What changed → Verification | Scope, Tradeoffs, Blast radius |
| `design` | Why → Changed screens → Design comparison → Verification | Scope, Blast radius |
| `fix` | Problem → Change → Verification | Scope, Blast radius |
| `chore` | Why → What changed → Verification | Scope, Blast radius |

- **Why**: what is awkward today and what this PR improves, in two or three sentences. **Problem**: when it goes wrong, what goes wrong, and the cause.
- **What changed / Change**: by file or feature, with the reason when it is not obvious.
- **Changed screens**: before and after pictures. **Design comparison**: whether they match the approved design, and whether the main design screens are aligned too.
- **Scope**: what was left as is or left out on purpose. **Tradeoffs**: what this choice gives up. **Blast radius**: who is affected and what they need to do.
- **Verification**: the commands really run and their numbers. Include failures and skips with the reason. A `fix` compares before and after.

{{mode_section}}

## 5. Stack rules

### Framework: {{framework_name}}

{{framework_section}}

### Database and backend: {{db_name}}

{{db_section}}

### Hosting and deployment: {{hosting_name}}

{{hosting_section}}

### Design system: {{ui_name}}

{{design_section}}

## 6. Backend collaboration

When touching the backend, Claude **first explains the concepts, options and trade-offs, and decides together with the user**, then implements. Even when Codex writes the code, Claude does the explaining.

Covers:
- Access rules (RLS, security rules): public read / owner only / staff roles
- Migrations: columns, indexes, grants, exposure
- Where credentials that bypass access rules, such as admin keys, are used
- Server boundaries: server actions or route handlers, and what the guards cover
- External services such as payments and webhooks

An explanation covers the concept, why this choice, and the alternatives. Decisions and trade-offs go into the technical design doc (§2).

### Security gate

- **Covers**: authentication, authorization (RLS, roles), money, secrets, personal data, file uploads, webhooks, and migrations that change permissions or schema. `security.py scope` decides from the changed files.
- **How**: `/lofo-dev-harness:security-gate` runs automated checks, then the checklist, then an independent review that ends in `VERDICT: GO / NO-GO`. The automated checks cover secrets, SQL and filter injection, upload limits, login attempt limits, authorization, weak hashing, RLS and dependency advisories.
- **Five essentials before launch**:
  1. Validate input on the server (SQL injection).
  2. Limit login attempts (brute force).
  3. Store passwords only as hashes.
  4. Limit uploaded file types and sizes.
  5. Audit dependencies (`{{audit_level}}` or above blocks).
{{#codex}}
- **Codex gives the verdict**, reviewing read-only in a context separate from the author's. If Codex cannot review, {{substitute_rule}}
{{/codex}}
{{^codex}}
- **A Claude independent reviewer who did not write the change gives the verdict**, reviewing read-only.
{{/codex}}
- **Nothing is merged or deployed before GO.** On NO-GO, fix and review again. After three NO-GO rounds in a row, ask the user.
- **Records**: the prompt, scan results, review output and a summary go in `{{reviews_dir}}/<date>-<name>/`, committed with the change. Accepted risks go in the decisions file with a date.
- Before launch, run a full check once (`/lofo-dev-harness:security-gate --launch`).

## 7. Gates (required before done and before a PR)

{{gates_list}}

As one line: `{{gates_chain}}`

- e2e: {{e2e_line}}. e2e is the standard of proof; a manual smoke check does not count.
- Report gates and e2e as passing only from a run on the final code. If the code changed during a run, run it again from the start.
- For a new screen or a changed flow, have a subagent with no context walk through it as a first-time user, to find where people get stuck.
- When a core flow changes (orders, payments, cancellation, permissions), have a subagent look for missing test cases: double taps, late taps, undo, retry after failure.
- QA runs its dev server on a dedicated port (`{{qa_port}}`), so it never tests a dev server from another worktree by mistake.
- When the same kind of bug happens twice, do not stop at the fix: use `/lofo-dev-harness:correct` to build a guard that keeps it from coming back.
- For anything you could not verify, say why and give the command to run next.
- End the completion report with how the user can check it themselves (`{{dev_cmd}}` → the URL to open).
{{#ci_review}}

### CI code review

- Opening a PR or pushing to it makes Claude review the last commit in GitHub Actions and leave `VERDICT: GO / NO-GO (head=<commit>)` in one PR comment. A new push updates the same comment.
- The `claude-review` check passes only on GO. It fails on a critical or high finding, on a review that did not finish, and on a draft PR.
- Do not merge before the check passes. If a finding is wrong or the merge cannot wait, merge **only when the user allows it**, and write the reason in the PR body.
- A review that did not finish is not a NO-GO. Find the reason in the run log (missing secret, usage limit, timeout) and run it again.
- Do not edit `.github/workflows/claude-review.yml` by hand. A PR that changes this file is reviewed by the changed version, so show the user what changed.
{{/ci_review}}

## 8. Docs and records

| Layer | Where | Holds |
|---|---|---|
| Work in progress | `{{handoff_path}}` | Handoff between sessions, open work, blockers |
| Approved specs | `docs/`, migrations (git) | Code rules, technical designs |
| Context and decisions | {{notes_where}} | Why things were decided, history |

- Only approved content moves into `docs/`. Work-in-progress thinking stays in the handoff.
- The top of the handoff file is the next session's starting point ("START HERE").
- After every merge or deploy, add one line to START HERE (what, how far, what is left), so the next session can pick up right away.
- Keep the handoff file at {{handoff_max_kb}} KB or less. Move older entries to an archive when it grows past that.

## 9. Deploys and operations

### Deploy order

Deploy only when the user asks or confirms. For a change to access rules or the schema, keep this order:

1. Open the PR and check that the preview build succeeds.
2. **Database first**: apply the access rules or migrations to the live database first, then check that what is live matches the files in the repository. New code must not hit old rules.
   - So write rules that work with both the old and the new code. Ship widening changes first; narrowing ones (dropping a field, tightening access) go out after the new code is live.
3. Merge the PR and wait for the deploy to finish.
4. **Check the live site**: confirm the new code is live at the real address (changed text, new script files) and open the core screens.
5. Add a line to START HERE in the handoff.

### Editing live data directly

When live data must change and there is no admin screen for it yet:
- Show the path and the new value first, and get the user's confirmation.
- Keep the previous value and write down how to restore it. Never put personal data in the repository.
- If the app notices changes through a value (a version, an updated-at time), bump it too.
- If the same change is likely again, leave an admin screen as a follow-up task.

### Right before a launch or an event

- Delete test data (test orders, counters, test accounts) and keep the settings. Show the list of what goes and what stays, and get confirmation first.
- Hold a rehearsal and write the result in the handoff.
- Right before and during the event, do not upgrade dependencies or change structure.

### Field feedback

- When several pieces of feedback arrive, do not fix them one by one. First collect them in a plan, `docs/plans/<date>-feedback.md`. In Claude Code, `/lofo-dev-harness:start-task` creates it from the template.
  1. Give each piece of feedback a D number. Numbers continue across the whole project.
  2. Ask the user what they need to decide, one question at a time with the recommendation first, and write the answer under that number.
  3. List the defaults you chose without asking separately, under "tell me if any of these is wrong".
  4. Write the live data to change and the work order.
- When a decision changes a product rule, update the product rules in the project guide of `AGENTS.md` too.
- When it is unclear whether something is broken or working as designed, check real numbers first (logs, timestamps in the database).

### Wrap-up (end of an event or a service)

- Keep the data and stop writes: deploy rules that deny every write, and reads too if nobody needs them. The original rules stay in the repository; to bring the service back, deploy that file again.
- Pause the hosting. Write how to bring it back in the handoff and under "Project-specific rules" in this doc.
- Put later tasks with their dates in a task app or calendar: when personal data must be deleted, when a domain or plan expires.
- Collect the ways of working you decided outside the harness, and consider moving them into the harness for the next project.

## 10. Integrations

{{integrations_list}}
