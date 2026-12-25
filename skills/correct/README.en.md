# Repeated mistakes (`correct`)

[About the harness](../../README.en.md) · [한국어](README.md)

The full procedure Claude follows is in [`SKILL.md`](SKILL.md).

Turn a mistake that keeps happening into something the repository prevents.

1. **Collect evidence**: bug records (found through the project's instructions, or by searching), reverts, fix commits, review comments and workaround comments. It reports what it read and what it could not.
2. **Group by cause**, not by symptom or folder. A mistake counts as repeated after two separate incidents.
3. **Test the guards that exist**: the guard must fail on the code before the fix (past), pass on the current code (present), and fail when the same mistake is put somewhere else (variant). A guard that passes all three means the mistake is already prevented. Tests run the lightest way that works: on the old file alone, then by undoing the fix in place in files you have not changed (restored right after), and in a temporary worktree only as a last resort.
4. **Choose the strongest prevention that works**: structure, then types, then a lint or CI check whose error names the fix, then a test, and docs only for judgment calls.
5. **Show at most three candidates and stop**, plus at most one high-harm mistake that happened only once. Nothing in the repository changes before you pick. It asks whether to record the candidates you did not pick as issues.
6. **Build the one you pick and prove it.** **One candidate = one issue = one commit = one PR**: it opens an issue for the pick (the mistake, evidence, the three test results, the chosen level), works on a branch named after it, and puts the guard, its test cases and the record updates in one commit with a `Closes #n` PR. It proves the guard with the same three tests. The past mistake and the variant stay as test cases of the new guard (lint rule cases, `@ts-expect-error` type tests, regression tests), so CI keeps proving it. Then it runs the gates, and the security gate when the change touches auth, permissions, money or personal data. Files it touched are restored; your own changes are left alone.
