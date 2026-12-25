# Hooks

[About the harness](../README.en.md) · [한국어](README.md)

`PreToolUse` hooks remind Claude of the harness rules at the moment they apply. Only the two marked "blocks" block; the others only remind. They stay silent in projects without `.harness/config.json`.

- **Codex first**, before editing a source file when Codex is enabled. Small edits (20 lines or fewer) skip it unless the path is backend-sensitive, where the reminder is stronger.
- **Security gate**, before editing a security-sensitive path, whether or not Codex is enabled.
- Each of these two shows once per file per session.
- **Ask first**, before `git commit`, `git push`, `gh pr create|merge` or a deploy (`vercel --prod`, `firebase deploy`, `supabase db push`, `gcloud … deploy`): these happen only when the user asks. Before `gh pr create` it also names the PR body format for each type.
- **Issue first** (blocks): with the issue-first workflow on (`workflow.issueFirst`), `gh pr create` without `Closes #n` or `Refs #n` in the body is blocked. It covers PRs that Claude creates, not those made by Codex or people.
- **Stage gate** (blocks): with `workflow.stageGate` on, `feat` and `design` work cannot edit screen code before the design is approved, open a PR without a design comparison, or merge or deploy with differences left or a security GO missing. See [Stage gate](#stage-gate-workflowstagegate).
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
