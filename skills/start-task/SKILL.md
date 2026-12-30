---
name: start-task
description: Start a new task. Checks for uncommitted work, updates the default branch, proposes and creates a work branch, then loads this project's harness (AGENTS.md block, dev-harness doc, .harness/config.json, handoff) and says which process stage the task starts at. Use for "start a task", "start coding", "작업 시작", "작업 준비", "main pull 받고 작업 시작", "새 브랜치 파서 작업".
argument-hint: "<task description>"
---

# start-task

Answer in the project's language (`language` in `.harness/config.json`), or in the user's language when there is no config.

## 1. Task description

Take it from the arguments. If there are none:
- In an issue-first project (`"workflow": {"issueFirst": true}`), list the issues that can be built: `gh issue list --state open --label "<ready label>"` (names in 2-1). Drop any whose "Before starting" names an open issue. Ask one question: which one to start, with the first in its epic's order, or else the oldest, as the recommendation.
- Otherwise, or when the list is empty, ask one question: what task to start.

## 2. Uncommitted work

```bash
git status --short
git branch --show-current
```

- Clean tree: continue.
- Changes present: show them and ask one question:
  - continue, and the changes come along to the new branch
  - cancel, and the user commits or stashes first
  On cancel, stop.
- Already on a work branch with uncommitted work, and the user did not clearly ask for a *new* task: recommend continuing on the current branch instead of creating a new one.

## 2-1. Issue (issue-first projects)

Do this step when `.harness/config.json` has `"workflow": {"issueFirst": true}`. Skip it otherwise.

- Look for an open issue that already describes the task: `gh issue list --state open --search "<key words>"`. If one fits, ask one question: use #<number> (Recommended) / create a new issue.
- **An epic is never the task itself.** If the best match is an epic, pick one of its open sub-issues.
- **Big work that needs two or more PRs**: propose an epic and its issues, each finished by one PR, in order. Ask one question: create them as proposed (Recommended) / change the split / one issue only. Then create the epic (title `epic: <the big work>`, the `epic` format), create the issues, link them, and start with the first one that is not blocked.
  ```bash
  gh issue edit <epic> --add-sub-issue <issue>
  # older gh without that flag:
  gh api "repos/{owner}/{repo}/issues/<epic>/sub_issues" -F sub_issue_id="$(gh api "repos/{owner}/{repo}/issues/<issue>" --jq .id)"
  ```
- Otherwise create one. Title: the task in one line. Body: the format for the task's type from `${CLAUDE_PLUGIN_ROOT}/templates/<language>/issue.md`, in the project language:
  - `feat` for something new, `design` for a change to how existing screens look, `fix` for something that behaves wrongly, `chore` for the rest (`docs`, `refactor` and `test` too). The branch in step 3 uses the same judgment. For a reported bug, classify it first with the table in "When a bug comes in" (§2 of the dev-harness doc): find where the expected behavior was decided. If it works as decided and the policy or the look should change, it is a `feat` or `design`, not a `fix`. If the decision is written nowhere, ask one question.
  - When a report holds both a bug and a change, make two issues that name each other and start with the bug.
  - Fill it from what the user said and what the code shows. For a `fix`, never make up the steps or the cause: write what is not known yet, and ask one question only when the bug cannot be understood without the answer.
  - Leave only the stages this task needs in the to-do list. Leave out the template's comment, its type line and the optional sections with nothing to say.
  ```bash
  gh issue create --title "<title>" --body-file <filled body>
  ```
  In an issue-first project this needs no extra confirmation.
- **Ready or not.** Check the four conditions under "Working from issues" (§3 of the dev-harness doc): a checkable result, nothing left for the user to decide (including the design, when screens change), earlier issues closed, no overlap with an issue in progress.
  - An earlier issue is still open, or the files overlap: say which, and ask one question: start another issue (Recommended) / start this one anyway.
  - Something is undecided: start at that stage with the user, without a status label. Add the ready label when all four hold.
- **Status labels**, one at a time, in the project language:

  | ko | en | When |
  |---|---|---|
  | `준비됨` | `ready` | all four conditions hold |
  | `진행 중` | `in progress` | development starts |
  | `결정 필요` | `needs decision` | blocked on the user; comment with one question and a recommended answer |
  | `확인 대기` | `in review` | the PR is open |

  ```bash
  gh label list --search "<label>"          # create only when it is missing: gh label create "<label>"
  gh issue edit <number> --remove-label "<old>" --add-label "<new>"
  ```
- If `gh` is missing or not signed in, say so and stop: the workflow needs it. Suggest `! gh auth login`.
- Keep the issue number for the branch name and the report.

## 3. Branch name

Format `<type>/<slug>`, or `<type>/<issue number>-<slug>` in an issue-first project:
- `type`: `feat` (feature), `design` (changes how existing screens look; if fields or stored data change too, it is a `feat`), `fix` (bug), `refactor`, `chore` (config, tooling), `docs`, `test`.
- `slug`: English kebab-case, 2–4 key words, at most 40 characters. Translate a description in another language by meaning, not word for word.

| Task description | Branch |
|---|---|
| Reset scroll position after submitting the form | `fix/form-submit-scroll-reset` |
| Add infinite scroll to the article list | `feat/article-infinite-scroll` |
| Make the sign-up buttons bigger and move the notice up | `design/sign-up-buttons` |
| 상단 내비게이션 컴포넌트 정리 | `refactor/top-navigation` |

Confirm with one question:
- use the proposed name (Recommended)
- another name, as "Other"
- cancel

If the branch already exists, propose the name with `-2`, then `-3`.

## 4. Update the default branch and create the work branch

```bash
DEFAULT=$(git symbolic-ref --quiet --short refs/remotes/origin/HEAD 2>/dev/null | sed 's|^origin/||')
DEFAULT=${DEFAULT:-main}
git checkout "$DEFAULT"
git pull --ff-only origin "$DEFAULT"
git checkout -b "<branch>"
```

- If there is no `origin` remote, skip the pull and branch from the local default branch.
- Stop on any error and show it: conflicts, a pull that is not fast-forward, or a missing default branch (list `git branch -a`).

## 5. Load the harness

If `.harness/config.json` exists, read these:
- `AGENTS.md`: the block between the lofo-dev-harness markers, plus the project guide below it
- the dev-harness doc: `docs.devHarness` in the config, default `docs/dev-harness.md`
- the handoff file: `docs.handoff`, default `.harness/handoff.md`. Read the "START HERE" part.
- the config itself: mode, Codex model and effort, gates, e2e

If there is no config, say "the harness is not set up here; run `/lofo-dev-harness:init`". Load `AGENTS.md` and `CLAUDE.md` if they exist and continue.

Then decide:
- **Starting stage**, using §2 of the dev-harness doc:
  - a new feature without written requirements → stage 1
  - requirements exist but there is no design → stage 2 or 3. A new screen or a changed user flow starts at stage 2 with `/lofo-dev-harness:wireflow`.
  - a change to how existing screens look → visual design first (stage 2 when the structure or navigation changes), then the user's approval, then stage 5
  - a bug → the `fix` order in "When a bug comes in" (§2): reproduce and classify, contain it first if damage is happening now, then the cause. With Codex enabled, start the cause with a read-only Codex diagnosis. Classify here too when the project is not issue-first. If the fix later needs a policy or design change, stop and split it off as that section says.
  - a small change that keeps the look → stage 5
- **Stage gate** (`"workflow": {"stageGate": true}`, `feat` and `design` branches): run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/stage.py" status` and put the open stages in the report. Record stages as they are settled, following "Stage gate" in §2 of the doc. A stage the user already approved before this branch existed can be recorded now with its evidence; ask when you cannot find the user's own words.
- **gstack gate** (`"workflow": {"gstackGate": true}`): run `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/gstack_gate.py" status`. On `feat` and `design` work without a finished `/autoplan`, make `/autoplan` the next step, before any code and before handing code to Codex. Plan a `/review` as the last step before the PR for every type of work.
- **Backend-sensitive work**: the task touches the database, auth, server boundaries or migrations, or the likely files match `codexRouting.backend`. Plan to explain concepts and options before implementing (§6 of the doc), and say so.
- **Security gate**: say up front when the task touches auth, permissions, money, secrets, personal data, uploads, webhooks or permission migrations. It will need GO from `/lofo-dev-harness:security-gate` before merge, so plan time for that review.
- **Field feedback**: if the task is a batch of feedback (from a trial, a rehearsal or a live event), do not fix items one by one. Create `docs/plans/<YYYY-MM-DD>-feedback.md` from `${CLAUDE_PLUGIN_ROOT}/templates/<language>/feedback-plan.md`, continuing the D numbers from earlier plans in `docs/plans/`. Fill in each item, then ask what needs deciding one question at a time with the recommendation first. Start the work only after the plan is settled (§9 of the dev-harness doc).
- **UI work**: if the task builds or changes screens, read the design system doc (`designSystem.doc`, default `design/system.md`) and plan to look up existing components before writing new ones. If `designSystem` is missing or `none`, suggest `/lofo-dev-harness:design-system` first; do not block a small fix on it.
- **Codex**: if `models.codex.enabled`, say that implementation, review and diagnosis go to Codex through `/lofo-dev-harness:codex-delegate`, with the configured model and effort.

## 6. Report

```
Ready.

Issue:   <#number and link, its epic if any, in an issue-first project>
Branch:  <branch>
Base:    <git log --oneline -1 of the default branch>
Harness: <e.g. "collaborative · Codex <model> <effort> · gates: lint, typecheck, build" | "not set up: run /lofo-dev-harness:init">
Start:   <stage and why>
Notes:   <backend-sensitive? handoff blockers?>
```

Write the report in the project's language.

In an issue-first project, also add a short comment on the issue: the branch and the starting stage. When the work starts at development, change the status label to in progress.

## Errors

| Situation | What to do |
|---|---|
| No default branch found | Show `git branch -a` and ask which branch to start from |
| Pull conflict or not fast-forward | Stop, show the files, and ask the user to resolve |
| Branch name taken | Propose `-2`, `-3` |
| No `origin` remote | Create the branch locally |
