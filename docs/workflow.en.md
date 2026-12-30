# Workflow

[About the harness](../README.en.md) · [한국어](workflow.md)

Pick the type of work first, then follow its order. A step that is not needed is dropped with a reason. The full rules go into the `docs/dev-harness.md` that init generates in your project.

| Type | Order |
|---|---|
| New feature (`feat`) | planning → screen design → visual design → technical design → development → QA and design comparison → security gate → release |
| Design change (`design`): look only | update the design → user approves → code → design comparison → release |
| Design change (`design`): structure or navigation | screen design and UX review → design → user approves → code → design comparison → release |
| Bug (`fix`) | reproduce and classify → contain it first (if urgent) → confirm the cause → fix → QA → security gate → release and check live |

- When input fields or stored data change, follow the new feature order.
- A request to change a screen in the middle of the work also starts from the design and is approved again.
- To block new features and design changes from skipping steps, turn on the [stage gate](../hooks/README.en.md).
- To make sure gstack `/autoplan` (before code) and `/review` (before a PR) are not forgotten, turn on the [gstack gate](../hooks/README.en.md).
- To have every PR reviewed automatically, turn on [code review in CI](#code-review-in-ci-cireview).

## Working from issues (`workflow.issueFirst`)

The usual GitHub way of working: every task is an issue, and big work is grouped under an epic. Turn it on in init, or set `"workflow": {"issueFirst": true}`.

| Unit | Meaning | Finished when |
|---|---|---|
| Epic | one big piece of work that needs two or more issues | every issue is closed and the user has checked "Done when" |
| Issue | one task inside it. Small work is an issue without an epic | its PR is merged |
| PR | the code that finishes one issue | it is merged |

1. **One issue = one PR.** New work starts as an issue. `start-task` picks a matching open issue or creates one in the format for the type of work, and the branch name carries its number (`feat/12-…`).
   - `feat`: Goal · Decided · Done when · To do
   - `design`: What should look different · Decided · Done when · To do (What stays only when there is something)
   - `fix`: What happened · Steps to reproduce · Expected behavior · To do (Cause, Suggested fix and Split off only when there is something)
   - `chore`: Why it is needed · What to change · To do (What stays only when there is something)
   - "Before starting" is added when another issue must finish first or the work may overlap.
   - `epic`: Goal · Decided · Done when · Issue order. Its issues are linked as GitHub sub-issues.
   - The formats are in `templates/<language>/issue.md`. The harness does not create GitHub's web forms (`.github/ISSUE_TEMPLATE/`).
2. **Build from ready issues**: an issue gets the `ready` label when its result can be checked, nothing is left to decide, the issues before it are closed, and it does not overlap with an issue in progress. After that its state is `in progress`, `needs decision` or `in review`. `start-task` without a task description shows the `ready` issues.
3. **Progress on the issue**: the body holds a checklist of only the stages the work needs (planning, screen design, visual design, technical design, development, QA, security gate, release). Each finished stage is checked and gets a comment with links. The issue list shows how far each task has come.
4. **The PR closes the issue**: the PR body says `Closes #n`, and merging closes the issue. `Refs #n` is for the exception that has to be split, such as releasing the database first.
5. **Enforced**: a hook blocks creating a PR without an issue reference. Epics, labels and one PR per issue are rules Claude follows; no hook enforces them.

With the workflow on, creating issues, progress comments and label changes need no extra confirmation. Commits, pushes, PRs and merges still happen only when the user asks.

## Code review in CI (`ciReview`)

Every time a PR is opened or pushed to, Claude reviews its last commit in GitHub Actions. It runs even when a session forgets to review, and as a required check it also stops merges made on the GitHub website.

| Result | `claude-review` check |
|---|---|
| GO: no critical or high finding, and the whole change was read | passes |
| NO-GO: a critical or high finding | fails |
| No verdict: an error, a usage limit, a timeout, a missing secret, a PR from a fork | fails |
| Draft PR | fails (not reviewed) |

The verdict stays in one PR comment as `VERDICT: GO (head=<commit>)`, and a new push updates that comment.

To turn it on:

1. Add `"ciReview": {"enabled": true}` to the config and run `/lofo-dev-harness:init --refresh`. This creates `.github/workflows/claude-review.yml`.
2. Add one repository secret. To use a Claude subscription, put the value from `claude setup-token` in `CLAUDE_CODE_OAUTH_TOKEN`. To pay through the API, put the key in `ANTHROPIC_API_KEY`. The Claude GitHub App is not needed.
3. Watch the results for a few days. Until the check is required, a failure does not stop a merge on GitHub.
4. Once you trust the findings, make `claude-review` a required check in the branch protection of `main`. A private repository needs GitHub Pro or higher.

Good to know:

- Each PR and push uses your subscription (or API credit) and GitHub Actions minutes. A new push stops the review of the commit before it. Set the model with `ciReview.model`.
- Of the PRs that bots open, only those by bots in `ciReview.allowedBots` are reviewed. GitHub keeps separate secrets for Dependabot, so its PRs also need the secret there.
- Claude only reads files. It cannot run commands or change code, so tests and builds still run elsewhere. It does not see the contents of lockfiles such as `pnpm-lock.yaml`.
- Anyone who can write to the repository can change this workflow file in a PR and avoid the review. It guards against mistakes, not against someone who wants to get around it.
- To turn it off, turn it off in the config and delete the workflow file. If the check is required, remove that first.

## When a bug comes in

A bug is classified before it is fixed. The question is "did we decide it should work this way?". This is the common practice of handling incidents, problems and changes separately, cut down for a small team.

| What was found | Where it goes |
|---|---|
| It does not work as decided | `fix`: reproduce and classify → contain it first (if urgent) → confirm the cause → fix → QA → security gate → release and check live |
| It works as decided, but the policy should change | a new issue in the `feat` order |
| It works as decided, but it should look different | a new issue in the `design` order |
| The data, a setting or how it was used is the problem | fix it after confirmation, or explain |

When a fix turns out to need a policy or design change, the bug's PR only brings back the decided behavior and the rest becomes a new issue. Claude classifies by these rules; no hook enforces it.

## PR body formats

Each commit type has a set PR format (`templates/<language>/pr.md`), so why a change was made and how it was checked are always in the same place. Headings and text are in the project language.

| Type | Always | Only when there is something to say |
|---|---|---|
| `feat` | Why · What changed · Verification | Scope · Tradeoffs · Blast radius |
| `design` | Why · Changed screens · Design comparison · Verification | Scope · Blast radius |
| `fix` | Problem · Change · Verification | Scope · Blast radius |
| `chore` (also `docs`, `refactor`, `test`) | Why · What changed · Verification | Scope · Blast radius |

The formats go into `AGENTS.md` and dev-harness §3, and a hook repeats them right before a PR is created. They never block a PR. In a project that already uses the harness, update the plugin and run `/lofo-dev-harness:init --refresh` to update its docs.
