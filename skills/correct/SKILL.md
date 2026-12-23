---
name: correct
description: Find the mistakes that keep coming back in this repository and make the repository stop them. Reads bug records, reverts, fix commits and review comments, groups incidents by cause, tests whether the existing guards really catch each mistake (past, present and variant tests, the lightest way that works), shows at most three candidates and stops. Builds only the one the user picks, at the strongest level that works (structure, types, lint, test, docs), and proves the new guard with the same three tests, kept as test cases so CI keeps proving it. Use for /correct, "반복되는 실수 막기", "같은 버그 다시 안 나게", "재발 방지", "correct".
argument-hint: "[area or mistake to focus on]"
disable-model-invocation: true
---

# correct

Turn a mistake that keeps happening into something the repository prevents. Code review and hunting for new bugs are not this skill's job; it works from mistakes that already happened.

Talk to the user in the project language (`language` in `.harness/config.json`), or in the user's language when there is no config. The skill works without `.harness/config.json`.

## Rules

- Change no project file until the user picks a candidate in step 5. Steps 1–4 only read, except the short, restored edits of step 3.
- Never touch the user's uncommitted changes or branches. In step 3, edit a file in the working tree only when it has no uncommitted changes, and restore it right after the test.
- Use a temporary worktree only when nothing lighter works. Create it outside the repository and remove only the worktrees this run created.
- Never touch production, a hosted database or a deploy.
- Never present a guess as a result. A test you could not run is "not verified", with the reason. It never counts as a pass.
- Do not commit, push or open a PR unless the user asks.

## 0. Start

- Work from the repository root (`git rev-parse --show-toplevel`). Show `git status --short` and the current branch, so the user knows what is already uncommitted.
- If an argument names an area or a mistake, focus the search there, but still report what else looks repeated.
- Note the time span you will read: the last 3 months of history by default, or since the start if the repository is younger.

## 1. Collect evidence

Find where this project records bugs. Read the instruction files first (`AGENTS.md`, `CLAUDE.md`, the dev-harness doc when there is one, `README`), then search the repository for bug records, incident notes and postmortems. Do not assume a path.

Read, within the time span:
- bug records and incident notes
- reverts: `git log --oneline --grep='^Revert' --since=<date>`
- fix commits: `git log --oneline -i --grep='fix' --since=<date>`, and their diffs when the message is not enough
- review comments on merged PRs, when `gh` works: `gh pr list --state merged --limit 50`, then `gh api repos/{owner}/{repo}/pulls/<n>/comments` (read only)
- harness records, when present: field feedback plans (`docs/plans/*-feedback.md`), security review folders and accepted risks, the handoff
- code comments that explain workarounds (`HACK`, `WORKAROUND`, `XXX`, "temporary", "until")

Report what you read, with counts, and what you could not read and why.

## 2. Group by cause

Group incidents by cause, not by symptom, file or folder. Two incidents in different places can be one mistake; two incidents in one file can be two.

- Write one line per group: why these are the same mistake. If you cannot write that line, do not group them.
- A mistake is **repeated** when it happened in two or more separate incidents. Several commits that fix one bug count as one incident.
- Keep a separate note of mistakes that happened once but could seriously harm personal data, money or permissions.

## 3. Test the guards that exist

Shortlist first: the repeated groups most likely to make the final list, plus at most one high-harm one-off. Test only those.

For each, find the real guard (a test, lint rule, type, CI step or check script). A record saying "covered by a test" is a claim, not a result. Then run three tests:

| Test | Run the guard on | Expected |
|---|---|---|
| Past | the code right before the fix | fails |
| Present | the current code | passes |
| Variant | the current code with the same mistake put somewhere else that has the same shape | fails |

Run them the lightest way that works, and say which way you used:

1. **The old file alone.** When the guard looks at one file at a time (a lint rule, a pattern check, a schema check), take the old content with `git show <fix commit>^:<path>` and run the guard on it. If the tool can read stdin as a given path (for example `eslint --stdin --stdin-filename <path>`), use that, so the project's config applies as it would to the real file.
2. **Undo the fix in place.** When the guard needs the rest of the code (a test, a type check), and the files the fix touched have no uncommitted changes:
   ```bash
   git diff --quiet HEAD -- <paths>                      # must succeed first
   git diff <fix commit>^ <fix commit> -- <paths> | git apply -R   # undo only the fix
   <run the guard>
   git checkout HEAD -- <paths> && git diff --quiet HEAD -- <paths>   # restore and confirm
   ```
   If the reverse patch no longer applies, undo the fix by hand in those files. The Variant test works the same way: put the same mistake into a file with no uncommitted changes, run the guard, restore it, and delete any file you added. Restore even when the run fails.
3. **A temporary worktree**, only when the guard must run on the whole old commit (a build-level check, or dependencies that changed since). Make it outside the repository, detached, and remove it when done:
   ```bash
   WT="$(mktemp -d)/correct-<group>"
   git worktree add --detach "$WT" <fix commit>^
   # ... run the guard ...
   git worktree remove --force "$WT" && git worktree prune
   ```
   Installing dependencies there is the slow part. Do it only when the guard cannot run without them.

Run only the guard itself (one test file, one lint rule on the files involved), not the whole suite, unless that is the only way. An install, build or import error is not a result: read the failure and confirm it failed for the intended reason. The Present test runs on the working tree as it is; if the user has uncommitted changes in the files involved, say so next to the result.

For the Variant test, choose a place where the same mistake could really happen (a sibling module, a copied function, the other caller), and say why you chose it. When there is no guard at all, the Past and Variant results are "no guard": that is the gap.

A group whose guard gives all three expected results is already prevented. Drop it from the candidates and list it as covered.

## 4. Choose how to prevent it

For each remaining group, go down this list and stop at the first level that works. Say why each stronger level does not.

1. **Structure**: remove the way to make the mistake. One owner for each piece of state, one supported way for each task, one shared function instead of copies, a single source instead of hand-synced lists, no exported internals that invite the wrong use.
2. **Types**: the wrong code does not compile.
3. **Lint or CI check**: the error message names what to use instead. If the pattern is already common in the code, fail only on new occurrences.
4. **Test**: it fails when the behavior breaks, and does not fail when only internals change.
5. **Docs or agent rules**: only for judgment calls that a machine cannot decide.

Before adding a rule, check whether an existing rule can be widened. If structure or types make a mistake impossible, the rule that guarded it can go. A rule is not removed just because it has not fired in a while.

## 5. Show candidates and stop

Show at most three repeated mistakes, most harmful and most frequent first. Do not pad the list to three. Separately, show at most one mistake that happened once but could seriously harm personal data, money or permissions.

For each candidate:
- the mistake in one line, and why the incidents share a cause
- the evidence: records, commits, PRs
- the three test results for the current guard, and the gap
- the recommended way to prevent it, and why nothing stronger works
- the risk of blocking good code
- whether it touches authentication, authorization, money or personal data (then step 6 needs the security gate)

Also list the groups dropped as already prevented, with their test results, and the incidents you did not group.

Then ask one question: which candidate to build, with the recommended one first and "none for now" as an option. Stop until the user answers.

After the answer, if candidates are left over and the repository is on GitHub (`gh auth status` works), ask one more question: record the others as issues so they are not lost (Recommended in an issue-first project) / do not record them. Each gets its own issue, written like the one in step 6, so a later run or a person can pick it up.

## One candidate = one issue, one commit, one PR

Everything for one candidate travels together:
- **one issue** that states the mistake and the plan,
- **one commit** with the guard, its test cases and the record updates, so the whole fix can be reverted at once,
- **one PR** that closes the issue.

Never put two candidates in one branch, commit or PR.

## 6. Build it and prove it

Build only the candidate the user picked.

1. **Issue.** In an issue-first project (`"workflow": {"issueFirst": true}`), create the issue without asking. Elsewhere, offer it once when the repository is on GitHub (Recommended), and go on without one if the user declines. Write it in the project language:
   - title: the mistake to prevent, in one line
   - body: the `chore` format in `${CLAUDE_PLUGIN_ROOT}/templates/<language>/issue.md`. Under "Why it is needed": why the incidents share a cause, the evidence (records, commits, PRs), and the three test results for the current guard with the gap. Under "What to change": the chosen level, why nothing stronger works, and the risk of blocking good code
   - to-do checklist: build the guard; prove it with the three tests; gates; security gate (only when needed); record
2. **Branch.** If the current branch is the default branch, propose `chore/<issue number>-correct-<slug>` (`chore/correct-<slug>` without an issue) and create it after a yes. Keep the user's uncommitted changes as they are.
3. **Build.** Claude builds it directly; this skill does not hand the build to Codex. Keep the change to the guard and what the guard needs.
4. **Prove, and keep the proof.** Add the past mistake and the variant as cases the guard's own tests check, so the proof runs with the gates and in CI every time:
   - a lint or check rule: invalid cases in the rule's tests, with the real past code and the variant, plus a valid case from the current code
   - types: a type test with the old wrong code under `// @ts-expect-error` (it fails as soon as that code compiles again)
   - a test: a regression test that reproduces the incident. Show it failing with the fix undone (section 3, way 2), then passing.
   - structure, with nothing left to run: write the old wrong code again and show that it no longer compiles or can no longer be written.
   Report each command with its result. If any result is not the expected one, it is not done: fix it, or report what is missing. With an issue, check its items as they are done and add a comment with the three results.
5. **Gates.** Run the project's gates (`gates` in `.harness/config.json`, or the checks its instructions name).
6. **Security gate.** If the change touches authentication, authorization, money or personal data, it needs GO from `/lofo-dev-harness:security-gate` before merge. Without the harness config, recommend an independent review instead.
7. **Record.** Write the rule, what enforces it and the related incidents where the project already keeps such records: its bug records, and a rules table in its instruction files if it has one. Do not invent a new document format. Remove rules whose mistake can no longer happen.
8. **Clean up.** Confirm that every file touched for the tests in section 3 is restored, that any worktree this run created is gone (`git worktree list`), and that `git status --short` shows only the user's earlier changes plus the new guard.
9. **Commit and PR, when the user asks.** Stage only the files of this candidate (never the user's earlier changes) and make **one** commit: the guard, its test cases and the record updates. Its message names the mistake prevented and the issue (`(#<number>)`). The PR body starts with `Closes #<number>` and follows the `chore` format in `${CLAUDE_PLUGIN_ROOT}/templates/<language>/pr.md` (the `fix` format when the pick also fixes a live bug), with the three test commands and their results under the verification heading. Leave out the template's comment and its `# chore` line.

## Report

- what you read, and what you could not
- the candidates, the one built, and the groups dropped as already prevented
- for the one built: the level chosen and why nothing stronger worked, and the three test commands with their results
- gates and security gate results, or why they were not run
- how each test was run (old file, undone in place, or worktree), and confirmation that everything touched was restored
- the issue for the candidate built, and the issues recorded for the others, with links
- next: one commit and one PR (`Closes #<number>`), only when the user asks
