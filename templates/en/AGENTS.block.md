# Working harness (shared by Claude Code and Codex)

Claude enters through `CLAUDE.md → @AGENTS.md`, and Codex reads this same file as its rules. This block takes precedence over the rest of the project's guides. The detailed source of truth is `{{dev_harness_path}}`.

- Stack: {{framework_name}} · {{db_name}} · {{hosting_name}} · {{pm}}{{#ui}} · {{ui_name}}{{/ui}}
- Mode: {{mode_name}}

## Starting work
- Start a new task in this order: update `main` → create a work branch → read the harness. In Claude Code, `/lofo-dev-harness:start-task <task>` does this.
- Before working, check `git status --short`, the current branch and the handoff file (`{{handoff_path}}`, if present).
- If a work branch has uncommitted work left over, keep going on it. Do not switch branches or stash it away.
- Pull `main` and create a new branch only when the user explicitly starts a new task.

## Reading order
1. `{{dev_harness_path}}`: roles, process, backend collaboration, gates, records
2. `.harness/config.json`: models, gate commands, QA port (model names live only in this file)
3. `{{handoff_path}}`: where the last session left off (if present)
4. `{{flows_dir}}/*.flow.json`: approved screens and flows (for UI work)
{{#ui}}
5. `{{design_doc}}`: design system, theme and how to find components (for UI work)
{{/ui}}

## Roles
{{#codex}}
- **Codex** goes first on implementation, code review and bug diagnosis. Always pass the model and effort from `models.codex` in `.harness/config.json` explicitly.
- **Claude** splits the work, decides, verifies and integrates Codex output, explains, and keeps records.
- When Codex is unavailable or rate-limited, Claude continues instead of stopping. Order: {{fallback_chain}}.
{{/codex}}
{{^codex}}
- This project does not use Codex. Claude implements as well. Model order: {{fallback_chain}} (hard calls go to the first, mechanical work and docs to the last).
{{/codex}}

## Rules
{{#collab}}
- Commit, push, open PRs and merge only when the user asks.
{{/collab}}
{{#autonomous}}
- Autonomous mode is not in this version of lofo-dev-harness yet. Until it ships, commit, push, open PRs and merge only when the user asks.
{{/autonomous}}
- Never commit directly to `main`. Always create a branch first.
- No external writes, deploys or hosted database changes without the user's confirmation.
- Never print secrets or tokens, and never put them in files or commits.
- For backend work (access rules, migrations, admin keys, server boundaries), explain the concepts and options first and decide together with the user before implementing.
- Changes in the security gate's scope (auth, authorization, money, secrets, personal data, uploads, webhooks, permission migrations) are not merged or deployed before `/lofo-dev-harness:security-gate` gives GO.
{{#ui}}
- Build screens from the design system ({{ui_name}}) components and tokens. Before writing a new component, check whether one exists ({{ui_lookup}}), and never write raw color, spacing or type values in code.
{{/ui}}
{{#tool_source}}
- The source of truth for how screens look, are laid out and flow is {{design_name}}. Change it there first, then align the flow files and the code, and check the screens against it. Bug fixes that do not change the look are the exception.
{{/tool_source}}
{{#issue_first}}
- New work starts as a repository issue, and the branch name carries its number (`feat/<number>-<summary>`). When a stage is done, check it on the issue and comment. One PR finishes one issue, and its body says `Closes #<number>` (`Refs #<number>` for the exception that has to be split). A hook blocks PRs without an issue reference.
- Big work that needs two or more issues is grouped under an epic issue with sub-issues. Only issues with nothing left to decide get the `ready` label, and building starts from `ready` issues (dev-harness §3).
{{/issue_first}}
- A new feature (`feat`) goes planning → screen design → visual design → technical design → development → QA and design comparison → security gate → release. A request that changes how a screen looks, even halfway through, goes design → the user's approval → code. A bug fix (`fix`) that keeps the look is exempt.
- Classify a bug before fixing it. If it does not work as decided, it is a `fix`. If it works as decided but the policy or the look should change, split it off as a change request in the `feat` or `design` order. When the decided behavior is written nowhere, ask the user. When damage is happening now, contain it first, then find the cause (dev-harness doc §2).
{{#stage_gate}}
- A hook enforces this order on `feat/…` and `design/…` branches. It blocks screen edits before the design is approved, PRs without a design comparison, and merges or deploys with differences left or a security GO missing. Stage records live in `.harness/work/` and are written only with the commands (dev-harness doc §2). Check that the design is approved before handing screen work to Codex too. Never record an approval or permission the user did not give.
{{/stage_gate}}
{{#gstack_gate}}
- A hook also enforces the gstack reviews: `feat` and `design` work cannot change code before `/autoplan` has run and been approved, and no work can open a PR before `/review` has finished on the current code. The hook keeps the record. Check that `/autoplan` is done before handing code to Codex too (dev-harness doc §2).
{{/gstack_gate}}
{{#ci_review}}
- Claude reviews the last commit of every PR in CI (the `claude-review` check). On NO-GO, fix it and push again, and do not merge before the check passes. If you think a finding is wrong, show the user why and let them decide (dev-harness doc §7).
{{/ci_review}}
- Write PR bodies in the format for their type: `feat` and `chore` use Why → What changed → Verification, `design` uses Why → Changed screens → Design comparison → Verification, `fix` uses Problem → Change → Verification. Optional sections and details are in the dev-harness doc §3.
- When a decision is needed, ask one question at a time with the recommended option first.
- Write explanations, questions and reports to the user in plain English from start to finish. Keep only file paths, commands and code names as they are. After a long task or a context summary, check the language again before writing the report.
- If the user does not follow an explanation, do not repeat it; explain again with simpler words and an example.

## Definition of done
- All gates pass: `{{gates_chain}}`
- e2e: {{e2e_line}}
- Report gates and e2e as passing only from a run on the final code. If the code changed during a run, run it again from the start.
- For anything you could not verify, say why and give the command to run next.
- After a merge or a deploy, add one line to START HERE in `{{handoff_path}}`: what, how far, what is left.
- End the completion report with how the user can check it themselves: `{{dev_cmd}}` → the URL to open.
