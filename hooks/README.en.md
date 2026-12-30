# Hooks

[About the harness](../README.en.md) · [한국어](README.md)

`PreToolUse` hooks remind Claude of the harness rules at the moment they apply. Only the three marked "blocks" block; the others only remind. They stay silent in projects without `.harness/config.json`.

- **Codex first**, before editing a source file when Codex is enabled. Small edits (20 lines or fewer) skip it unless the path is backend-sensitive, where the reminder is stronger.
- **Security gate**, before editing a security-sensitive path, whether or not Codex is enabled.
- Each of these two shows once per file per session.
- **Ask first**, before `git commit`, `git push`, `gh pr create|merge` or a deploy (`vercel --prod`, `firebase deploy`, `supabase db push`, `gcloud … deploy`): these happen only when the user asks. Before `gh pr create` it also names the PR body format for each type.
- **Issue first** (blocks): with the issue-first workflow on (`workflow.issueFirst`), `gh pr create` without `Closes #n` or `Refs #n` in the body is blocked. It covers PRs that Claude creates, not those made by Codex or people.
- **Stage gate** (blocks): with `workflow.stageGate` on, `feat` and `design` work cannot edit screen code before the design is approved, open a PR without a design comparison, or merge or deploy with differences left or a security GO missing. See [Stage gate](#stage-gate-workflowstagegate).
- **gstack gate** (blocks): with `workflow.gstackGate` on, code cannot be written without `/autoplan` and a PR cannot be opened without `/review`. See [gstack gate](#gstack-gate-workflowgstackgate).
- The hooks look only at commands that actually run. A command name that merely appears in a PR body or an issue comment does not count.

## Stage gate (`workflow.stageGate`)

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

## gstack gate (`workflow.gstackGate`)

Keeps the [gstack](https://github.com/garrytan/gstack) reviews from being forgotten. gstack is installed separately. Turn the gate on in init, or set `"integrations": {"gstack": true}` and `"workflow": {"gstackGate": true}`.

| When | Blocked if | Type of work |
|---|---|---|
| Editing code | there is no record of a finished and approved `/autoplan` | `feat` · `design` |
| Creating a PR (drafts excepted) | there is no record of a finished `/review`, or the code changed after it | all, `fix` and `chore` included |

- **The hook writes the record**, when the command gstack runs to close a review succeeds (the approval result of `gstack-autoplan`, or `gstack-review-log`). So it does not matter whether Claude or the user started the review, and one that was started and dropped does not count.
- A PR that changes only documents is not blocked. Committing the reviewed code as it is does not count as a change.
- An `/autoplan` that ran before the work branch was made counts for the one branch that edits code next.
- The `/autoplan` record is in `.harness/work/<branch>.json` and is committed. The `/review` record stays in the git directory, so a fresh clone has to run `/review` again.
- When the user says to skip a review, Claude records it with their words using `scripts/gstack_gate.py skip`.
- It looks at `gh pr create`, `gh pr ready`, PRs made with `gh api`, and the `create_pull_request` tool of a GitHub connector.
- **Limits**: it sees that a review ran to its end, not that the findings were fixed well. Code changed by Codex, people or shell commands is caught when the PR is created. Code pushed after the PR is open, and PRs made on the GitHub website, are not blocked. The type of work comes from the branch name, so a new feature started as `fix/` is not asked for `/autoplan`.
