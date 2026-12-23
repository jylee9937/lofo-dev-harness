"""Tests for hooks/codex-routing-reminder.py. Run: python3 -m unittest discover -s tests"""
import copy
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOK = ROOT / "hooks" / "codex-routing-reminder.py"
EXAMPLE = json.loads((ROOT / "examples" / "nextjs-supabase-vercel.config.json").read_text(encoding="utf-8"))


class HookTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_config(self, cfg):
        (self.project / ".harness").mkdir(exist_ok=True)
        (self.project / ".harness" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")

    def call(self, file_path, raw=None):
        stdin = raw if raw is not None else json.dumps(
            {"tool_name": "Edit", "tool_input": {"file_path": file_path}, "cwd": str(self.project)}
        )
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project))
        proc = subprocess.run(
            [sys.executable, str(HOOK)], input=stdin, capture_output=True, text=True, env=env, timeout=10
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        if not proc.stdout.strip():
            return None
        return json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"]

    def test_silent_without_harness(self):
        self.assertIsNone(self.call(str(self.project / "app" / "page.tsx")))

    def test_silent_when_codex_disabled(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["models"]["codex"] = {"enabled": False}
        self.write_config(cfg)
        self.assertIsNone(self.call(str(self.project / "app" / "page.tsx")))

    def test_reminds_on_source_file_with_configured_model(self):
        self.write_config(EXAMPLE)
        ctx = self.call(str(self.project / "src" / "features" / "form.tsx"))
        self.assertIsNotNone(ctx)
        self.assertIn("src/features/form.tsx", ctx)
        self.assertIn(EXAMPLE["models"]["codex"]["model"], ctx)
        self.assertIn("xhigh", ctx)
        self.assertIn("opus → sonnet → haiku", ctx)
        self.assertNotIn("백엔드 민감", ctx)

    def test_relative_path_is_resolved_against_project(self):
        self.write_config(EXAMPLE)
        self.assertIsNotNone(self.call("src/app/page.tsx"))

    def test_backend_path_gets_extra_line(self):
        self.write_config(EXAMPLE)
        ctx = self.call(str(self.project / "supabase" / "migrations" / "0001_init.sql"))
        self.assertIn("백엔드 민감", ctx)
        ctx = self.call(str(self.project / "src" / "features" / "order" / "actions.ts"))
        self.assertIn("백엔드 민감", ctx)

    def test_excluded_and_non_source_files_are_silent(self):
        self.write_config(EXAMPLE)
        for rel in ("docs/example.ts", "README.md", "src/types/global.d.ts", "package.json",
                    ".claude/hooks/x.js", "tests/e2e/home.spec.ts"):
            with self.subTest(rel=rel):
                self.assertIsNone(self.call(str(self.project / rel)))

    def test_file_outside_project_is_silent(self):
        self.write_config(EXAMPLE)
        with tempfile.TemporaryDirectory() as other:
            self.assertIsNone(self.call(str(Path(other) / "app" / "page.tsx")))

    def test_english_messages(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["language"] = "en"
        self.write_config(cfg)
        ctx = self.call(str(self.project / "supabase" / "migrations" / "0001_init.sql"))
        self.assertIn("Codex first", ctx)
        self.assertIn("Backend-sensitive path", ctx)

    def test_defaults_when_routing_missing(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg.pop("codexRouting")
        self.write_config(cfg)
        self.assertIsNotNone(self.call(str(self.project / "server" / "main.go")))
        self.assertIsNone(self.call(str(self.project / "node_modules" / "x" / "index.js")))

    def test_security_path_reminds_even_without_codex(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["models"]["codex"] = {"enabled": False}
        self.write_config(cfg)
        ctx = self.call(str(self.project / "src" / "app" / "login" / "actions.ts"))
        self.assertIn("보안 관문", ctx)
        self.assertNotIn("Codex 우선", ctx)
        self.assertIn("보안 관문", self.call(str(self.project / ".env.local")))
        self.assertIsNone(self.call(str(self.project / ".env.example")))
        self.assertIsNone(self.call(str(self.project / "docs" / "auth-notes.md")))

    def test_security_and_codex_lines_together(self):
        self.write_config(EXAMPLE)
        ctx = self.call(str(self.project / "supabase" / "migrations" / "0003_policies.sql"))
        self.assertIn("Codex 우선", ctx)
        self.assertIn("보안 관문", ctx)

    def test_custom_sensitive_pattern(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["security"] = {"sensitive": [r"^src/church/"]}
        self.write_config(cfg)
        self.assertIn("보안 관문", self.call(str(self.project / "src" / "church" / "notice.ts")))

    def test_bad_regex_and_bad_stdin_never_crash(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["codexRouting"]["code"] = ["(unclosed", r"\.tsx$"]
        self.write_config(cfg)
        self.assertIsNotNone(self.call(str(self.project / "src" / "a.tsx")))
        self.assertIsNone(self.call("", raw="not json"))
        self.assertIsNone(self.call("", raw=json.dumps({"tool_input": {}})))

    def payload(self, rel, session=None, **tool_input):
        data = {"tool_name": "Edit", "tool_input": dict(file_path=str(self.project / rel), **tool_input),
                "cwd": str(self.project)}
        if session:
            data["session_id"] = session
        return json.dumps(data)

    def call_with_state(self, raw):
        # Keep the once-per-session state inside this test's temp folder.
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project), TMPDIR=str(self.project))
        proc = subprocess.run([sys.executable, str(HOOK)], input=raw, capture_output=True, text=True,
                              env=env, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"] if proc.stdout.strip() else None

    def test_small_edit_skips_codex_reminder_but_not_backend_or_security(self):
        self.write_config(EXAMPLE)
        small = {"old_string": "a\nb", "new_string": "a\nb\nc"}
        big = {"old_string": "x", "new_string": "\n".join(["line"] * 40)}
        self.assertIsNone(self.call_with_state(self.payload("src/features/form.tsx", **small)))
        self.assertIn("Codex 우선", self.call_with_state(self.payload("src/features/form.tsx", **big)))
        # Backend paths remind even for a one-line edit.
        self.assertIn("백엔드 민감", self.call_with_state(self.payload("supabase/migrations/0002.sql", **small)))
        # Security reminder does not depend on size.
        cfg = copy.deepcopy(EXAMPLE)
        cfg["models"]["codex"] = {"enabled": False}
        self.write_config(cfg)
        self.assertIn("보안 관문", self.call_with_state(self.payload("src/app/login/form.tsx", **small)))

    def test_multiedit_write_and_replace_all_sizes(self):
        self.write_config(EXAMPLE)
        many = [{"old_string": "a", "new_string": "\n".join(["b"] * 8)}] * 3
        self.assertIsNotNone(self.call_with_state(self.payload("src/a.tsx", edits=many)))
        self.assertIsNone(self.call_with_state(self.payload("src/b.tsx", content="export const b = 1\n")))
        self.assertIsNotNone(self.call_with_state(self.payload("src/c.tsx", old_string="a", new_string="b",
                                                               replace_all=True)))

    def test_reminds_once_per_file_per_session(self):
        self.write_config(EXAMPLE)
        rel = "supabase/migrations/0003_policies.sql"
        first = self.call_with_state(self.payload(rel, session="s-1"))
        self.assertIn("Codex 우선", first)
        self.assertIn("보안 관문", first)
        self.assertIsNone(self.call_with_state(self.payload(rel, session="s-1")))
        # Another file, or another session, reminds again.
        self.assertIsNotNone(self.call_with_state(self.payload("src/other.tsx", session="s-1")))
        self.assertIsNotNone(self.call_with_state(self.payload(rel, session="s-2")))
        # A small edit does not use up the reminder for that file.
        small = {"old_string": "a", "new_string": "b"}
        self.assertIsNone(self.call_with_state(self.payload("src/later.tsx", session="s-3", **small)))
        self.assertIsNotNone(self.call_with_state(self.payload("src/later.tsx", session="s-3")))


GUARD = ROOT / "hooks" / "collab-guard.py"


class CollabGuardTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_config(self, cfg):
        (self.project / ".harness").mkdir(exist_ok=True)
        (self.project / ".harness" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")

    def call(self, command, raw=None):
        stdin = raw if raw is not None else json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.project)}
        )
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project))
        proc = subprocess.run([sys.executable, str(GUARD)], input=stdin, capture_output=True, text=True,
                              env=env, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)["hookSpecificOutput"]["additionalContext"] if proc.stdout.strip() else None

    def test_silent_without_harness(self):
        self.assertIsNone(self.call("git commit -m x"))

    def test_reminds_on_outward_actions(self):
        self.write_config(EXAMPLE)
        cases = {
            "git commit -m 'feat: x'": "커밋",
            "git -C repo commit -qF -": "커밋",
            "git -c user.name=a commit --amend": "커밋",
            "git push -u origin feat/x": "푸시",
            "gh pr create --title x": "PR 만들기",
            "gh pr merge 6 --merge": "PR 만들기",
            "npx vercel --prod": "배포",
            "vercel deploy": "배포",
            "firebase deploy --only database": "배포",
            "pnpm dlx firebase-tools deploy": "배포",
            "supabase db push": "배포",
            "gcloud run deploy api --source .": "배포",
        }
        for command, word in cases.items():
            with self.subTest(command=command):
                ctx = self.call(command)
                self.assertIsNotNone(ctx)
                self.assertIn(word, ctx)
        quiet = ("gh issue comment 1 --body \"next: git push and gh pr merge\"",
                 "git commit -F - <<'EOF'\nfix: x\n\ngit push happens later\nEOF")
        self.assertIsNone(self.call(quiet[0]), "a mention inside an argument is not a command")
        self.assertNotIn("푸시", self.call(quiet[1]), "a heredoc body is not a command")
        both = self.call("git add -A && git commit -m x && git push")
        self.assertIn("커밋", both)
        self.assertIn("푸시", both)

    def test_pr_create_names_the_body_format(self):
        cfg = copy.deepcopy(EXAMPLE)
        for lang, words in (("ko", ("왜 → 바뀐 것 → 확인", "문제 → 고친 방법 → 확인")),
                            ("en", ("Why → What changed → Verification", "Problem → Change → Verification"))):
            cfg["language"] = lang
            self.write_config(cfg)
            ctx = self.call("gh pr create --title x")
            for word in words:
                self.assertIn(word, ctx)
            path = Path(ctx.rsplit(": ", 1)[1])
            self.assertEqual(path, ROOT / "templates" / lang / "pr.md")
            self.assertTrue(path.is_file())
            for other in ("gh pr merge 6 --merge", "git push", "git commit -m x"):
                self.assertNotIn("pr.md", self.call(other))

    def test_quiet_on_local_commands(self):
        self.write_config(EXAMPLE)
        for command in ("git status --short", "git log --oneline -3", "git diff --stat", "git checkout -b feat/x",
                        "gh pr view 6", "gh pr list", "vercel env ls", "firebase emulators:exec 'pnpm test'",
                        "supabase db diff", "pnpm build"):
            with self.subTest(command=command):
                self.assertIsNone(self.call(command))

    def test_english_and_bad_input(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["language"] = "en"
        self.write_config(cfg)
        self.assertIn("only when the user asks", self.call("git push"))
        self.assertIsNone(self.call("", raw="not json"))
        self.assertIsNone(self.call("", raw=json.dumps({"tool_input": {"command": 3}})))



ISSUE_GUARD = ROOT / "hooks" / "issue-link-guard.py"


class IssueLinkGuardTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write_config(self, cfg):
        (self.project / ".harness").mkdir(exist_ok=True)
        (self.project / ".harness" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")

    def call(self, command, *args, raw=None):
        stdin = raw if raw is not None else json.dumps(
            {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(self.project)}
        )
        env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.project))
        proc = subprocess.run([sys.executable, str(ISSUE_GUARD), *args], input=stdin, capture_output=True,
                              text=True, env=env, timeout=10)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        if not proc.stdout.strip():
            return None
        out = json.loads(proc.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        return out["permissionDecisionReason"]

    def issue_first(self, lang="ko"):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["language"] = lang
        cfg["workflow"] = {"issueFirst": True}
        self.write_config(cfg)

    def test_off_unless_config_or_flag(self):
        self.assertIsNone(self.call('gh pr create --body "x"'))
        self.write_config(EXAMPLE)
        self.assertIsNone(self.call('gh pr create --body "x"'), "issueFirst is off by default")
        self.assertIn("Closes #", self.call('gh pr create --body "x"', "--required"))

    def test_blocks_without_reference(self):
        self.issue_first()
        for command in ('gh pr create --title "x" --body "hello"',
                        'gh pr create --title "docs (#11)" --body "a title number is not a link"',
                        "gh pr create --body-file - <<'EOF'\nno link here\nEOF"):
            with self.subTest(command=command):
                self.assertIn("이슈 연결이 없어", self.call(command))

    def test_allows_closing_and_partial_references(self):
        self.issue_first()
        for body in ("Closes #11", "closes: #11", "Fixes #3", "Resolved #7", "Refs #11", "Part of #2",
                     "Closes owner/repo#5", "Closes https://github.com/owner/repo/issues/9"):
            with self.subTest(body=body):
                self.assertIsNone(self.call(f'gh pr create --title "x" --body "{body}"'))
        heredoc = "gh pr create --title x --body-file - <<'EOF'\nCloses #11\n\nit's fine\nEOF"
        self.assertIsNone(self.call(heredoc))

    def test_reads_body_file(self):
        self.issue_first()
        (self.project / "body.md").write_text("## Summary\n\nRefs #4\n", encoding="utf-8")
        (self.project / "empty.md").write_text("## Summary\n", encoding="utf-8")
        self.assertIsNone(self.call("gh pr create --title x --body-file body.md"))
        self.assertIsNotNone(self.call("gh pr create --title x -F empty.md"))
        self.assertIn("missing.md", self.call("gh pr create --title x --body-file missing.md"))

    def test_fill_web_and_help(self):
        self.issue_first("en")
        self.assertIn("--fill", self.call("gh pr create --fill"))
        self.assertIn("--web", self.call("gh pr create --web"))
        self.assertIsNone(self.call("gh pr create --help"))

    def test_only_runnable_commands_count(self):
        self.issue_first()
        create = "gh pr " + "create"
        mention = "gh issue comment 11 --body-file - <<'EOF'\n- `" + create + "`: blocked without an issue\n" + create + " --body x\nEOF"
        self.assertIsNone(self.call(mention), "a heredoc body is not a command")
        self.assertIsNone(self.call('gh issue comment 11 --body "run ' + create + ' later"'))
        self.assertIsNotNone(self.call('cd repo && ' + create + ' --body "x"'))
        self.assertIsNotNone(self.call('git push -u origin b; ' + create + ' --body "x"'))
        self.assertIsNotNone(self.call('GH_DEBUG=1 ' + create + ' --body "x"'))

    def test_other_commands_and_bad_input(self):
        self.issue_first()
        for command in ("gh pr view 11", "gh pr merge 13 --merge", "git push", "gh issue create --title x"):
            with self.subTest(command=command):
                self.assertIsNone(self.call(command))
        self.assertIsNone(self.call("", raw="not json"))
        self.assertIsNone(self.call("", raw=json.dumps({"tool_input": {"command": 1}})))


if __name__ == "__main__":
    unittest.main()
