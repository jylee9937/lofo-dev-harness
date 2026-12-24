"""Tests for scripts/stage.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STAGE = ROOT / "scripts" / "stage.py"
CREATE = "gh pr create --title x --body x"


class StageTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write("app/page.tsx", "old\n")
        self.config(True)
        self.commit()
        # A stand-in for the GitHub CLI: answers `gh pr view` from pr.json, fails without it.
        bin_dir = self.tmp / "bin"
        bin_dir.mkdir()
        gh = bin_dir / "gh"
        gh.write_text('#!/bin/sh\ncat "{}"\n'.format(self.tmp / "pr.json"), encoding="utf-8")
        gh.chmod(0o755)
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.repo), PATH="{}:{}".format(bin_dir, os.environ["PATH"]))

    def tearDown(self):
        self._tmp.cleanup()

    # helpers
    def git(self, *args, cwd=None):
        proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              cwd=cwd or self.repo, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def write(self, rel, text, root=None):
        path = (root or self.repo) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def config(self, on, **workflow):
        self.write(".harness/config.json", json.dumps({"language": "ko", "workflow": dict(stageGate=on, **workflow)}))

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def branch(self, name):
        self.git("checkout", "-q", "-b", name)

    def pr(self, branch, files=(), oid=None):
        data = {"headRefName": branch, "headRefOid": oid or self.git("rev-parse", branch), "files": [{"path": f} for f in files]}
        (self.tmp / "pr.json").write_text(json.dumps(data), encoding="utf-8")

    def cli(self, *args, ok=True, script=STAGE):
        proc = subprocess.run([sys.executable, str(script), *args], cwd=self.repo, capture_output=True, text=True, env=self.env)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def hook(self, payload, *args, script=STAGE):
        payload = dict({"cwd": str(self.repo)}, **payload)
        proc = subprocess.run([sys.executable, str(script), "hook", *args], input=json.dumps(payload),
                              capture_output=True, text=True, env=self.env, timeout=30)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stderr, "")
        if not proc.stdout.strip():
            return None
        out = json.loads(proc.stdout)["hookSpecificOutput"]
        return out.get("permissionDecisionReason") or out["additionalContext"]

    def edit(self, rel="app/page.tsx", *args, **kw):
        return self.hook({"tool_name": "Edit", "tool_input": {"file_path": str(self.repo / rel)}}, *args, **kw)

    def run_cmd(self, command, *args):
        return self.hook({"tool_name": "Bash", "tool_input": {"command": command}}, *args)

    def approve(self):
        self.cli("pass", "plan", "--evidence", "docs/plan.md")
        self.cli("na", "flow", "--reason", "one screen")
        self.cli("pass", "design", "--evidence", "https://design.example/1", "--quote", "좋아, 이걸로 하자")

    def compare(self):
        self.cli("compare", "--evidence", "docs/shot.png", "--design-updated", "https://design.example/main")

    # editing screen code
    def test_off_by_default(self):
        self.config(False)
        self.branch("feat/1-x")
        self.assertIsNone(self.edit())
        self.write("app/page.tsx", "new\n")
        self.assertIsNone(self.run_cmd(CREATE))

    def test_screen_edits_wait_for_the_design(self):
        self.branch("feat/1-x")
        self.assertIn("기획, 화면 설계, 디자인", self.edit())
        self.assertIsNotNone(self.edit("app/new/form.tsx"), "a new file in a new folder counts too")
        for rel in ("lib/db.ts", "docs/a.html", "app/page.test.tsx", "tests/a.tsx", "README.md"):
            with self.subTest(rel=rel):
                self.assertIsNone(self.edit(rel))
        self.approve()
        self.assertIsNone(self.edit())

    def test_a_change_request_opens_the_design_again(self):
        self.branch("feat/1-x")
        self.approve()
        self.write("app/page.tsx", "new\n")
        self.compare()
        self.assertIsNone(self.run_cmd(CREATE))
        self.assertIn("reopen design", self.hook({"hook_event_name": "UserPromptSubmit", "prompt": "버튼을 더 크게 해 줘"}))
        self.assertIsNone(self.hook({"hook_event_name": "UserPromptSubmit", "prompt": "테스트 돌려 줘"}))
        self.cli("reopen", "design", "--reason", "버튼 크게")
        self.assertIn("디자인", self.edit())
        self.cli("pass", "design", "--evidence", "https://design.example/2", "--quote", "응 확정")
        self.assertIsNone(self.edit())
        self.assertIn("맞대어 본 기록이 없습니다", self.run_cmd(CREATE), "the old comparison does not count")

    def test_fix_and_chore_are_exempt(self):
        for name in ("fix/2-x", "chore/3-x", "refactor/x"):
            self.branch(name)
            self.assertIsNone(self.edit())
            self.write("app/page.tsx", name)
            self.assertIsNone(self.run_cmd(CREATE))
        self.cli("start", "--type", "design")
        self.assertIsNotNone(self.edit(), "a fix that changes the look can become design work")

    def test_unnamed_and_default_branches(self):
        self.assertIn("작업 브랜치", self.edit())
        self.branch("lofo/thing")
        self.assertIn("start --type", self.edit())
        self.cli("start", "--type", "fix")
        self.assertIsNone(self.edit())
        self.branch("feat/4-x")
        self.assertIn("feat", self.cli("start", "--type", "fix", ok=False))
        self.assertIsNotNone(self.edit())

    def test_design_work_skips_planning(self):
        self.branch("design/5-x")
        self.assertIn("화면 설계, 디자인", self.edit())
        self.assertIn("no plan stage", self.cli("pass", "plan", "--evidence", "x", ok=False))
        self.cli("na", "flow", "--reason", "looks only")
        self.cli("pass", "design", "--evidence", "x", "--quote", "좋아")
        self.assertIsNone(self.edit())

    def test_records_need_order_evidence_and_the_users_words(self):
        self.branch("feat/1-x")
        self.assertIn("earlier stages", self.cli("pass", "design", "--evidence", "x", "--quote", "y", ok=False))
        self.assertIn("--evidence", self.cli("pass", "plan", ok=False))
        self.cli("pass", "plan", "--evidence", "x")
        self.cli("na", "flow", "--reason", "x")
        self.assertIn("--quote", self.cli("pass", "design", "--evidence", "x", ok=False))
        self.assertIn("--quote", self.cli("skip", "design", "--reason", "urgent", ok=False))
        self.assertIn("settle first", self.cli("compare", "--evidence", "x", "--design-updated", "y", ok=False))
        self.assertIn("직접 고치지 않습니다", self.edit(".harness/work/feat-1-x.json"))

    def test_a_record_belongs_to_one_branch(self):
        self.branch("feat/a-b")
        self.approve()
        self.commit()
        self.branch("feat/a/b")
        self.assertIsNotNone(self.edit())

    def test_custom_screen_code(self):
        self.config(True, screenCode=[r"^ui/.*\.dart$"])
        self.branch("feat/1-x")
        self.assertIsNotNone(self.edit("ui/home.dart"))
        self.assertIsNone(self.edit("app/page.tsx"))

    # pull requests
    def test_pr_needs_a_current_comparison(self):
        self.branch("feat/1-x")
        self.assertIsNone(self.run_cmd(CREATE), "no screen code changed")
        self.write("app/page.tsx", "new\n")
        self.assertIn("확정하지 않은 단계", self.run_cmd(CREATE), "edits the hook did not see are caught here")
        self.approve()
        self.assertIn("맞대어 본 기록이 없습니다", self.run_cmd(CREATE))
        self.assertIsNone(self.run_cmd(CREATE + " --draft"))
        self.assertIsNotNone(self.run_cmd("gh pr ready"))
        self.assertIn("--design-updated", self.cli("compare", "--evidence", "x", ok=False))
        self.compare()
        self.assertIsNone(self.run_cmd(CREATE))
        self.commit()
        self.assertIsNone(self.run_cmd(CREATE), "committing the same code keeps the comparison")
        self.write("app/extra.css", "a{}\n")
        self.assertIn("화면 코드가 바뀌었습니다", self.run_cmd(CREATE))

    def test_deleting_a_screen_changes_the_comparison(self):
        self.branch("feat/1-x")
        self.approve()
        self.write("app/page.tsx", "new\n")
        self.compare()
        (self.repo / "app/page.tsx").unlink()
        self.assertIn("화면 코드가 바뀌었습니다", self.run_cmd(CREATE))

    def test_skipped_design_needs_no_comparison(self):
        self.branch("design/1-x")
        self.cli("na", "flow", "--reason", "x")
        self.cli("skip", "design", "--reason", "현장 요청", "--quote", "일단 코드부터 고쳐")
        self.write("app/page.tsx", "new\n")
        self.assertIsNone(self.run_cmd(CREATE))

    def test_only_runnable_commands_count(self):
        self.branch("feat/1-x")
        self.write("app/page.tsx", "new\n")
        self.assertIsNone(self.run_cmd("gh issue comment 1 --body-file - <<'EOF'\n" + CREATE + "\nEOF"))
        self.assertIsNone(self.run_cmd('echo "' + CREATE + '"'))
        self.assertIsNone(self.run_cmd("gh pr create --help"))
        self.assertIsNone(self.run_cmd(CREATE + " --repo other/place"))
        self.assertIsNotNone(self.run_cmd("git push && " + CREATE))

    # merge and deploy
    def ready(self, name="feat/1-x", *compare):
        self.branch(name)
        self.approve()
        self.write("app/page.tsx", "new\n")
        self.cli("compare", "--evidence", "x", *(compare or ("--design-updated", "y")))
        self.commit()

    def test_merge_waits_for_differences(self):
        self.ready("feat/1-x", "--left", "제목 크기")
        self.pr("feat/1-x")
        self.assertIsNone(self.run_cmd(CREATE))
        self.assertIn("제목 크기", self.run_cmd("gh pr merge 7 --merge"))
        self.assertIn("제목 크기", self.run_cmd("vercel deploy --prod"))
        self.assertIsNone(self.run_cmd("vercel deploy"), "a preview is not a release")
        self.compare()
        self.assertIn("커밋하지 않은", self.run_cmd("gh pr merge 7 --merge"))
        self.commit()
        self.assertIn("마지막 커밋이 다릅니다", self.run_cmd("gh pr merge 7 --merge"))
        self.pr("feat/1-x")
        self.assertIsNone(self.run_cmd("gh pr merge 7 --merge"))
        self.assertIsNone(self.run_cmd("vercel --prod"))

    def test_merge_from_another_branch(self):
        self.ready()
        self.pr("feat/1-x")
        self.git("checkout", "-q", "main")
        self.assertIn("git switch feat/1-x", self.run_cmd("gh pr merge 7"))
        self.git("worktree", "add", "-q", str(self.tmp / "tree"), "feat/1-x")
        self.assertIsNone(self.run_cmd("gh pr merge 7"))
        self.assertIsNone(self.run_cmd("cd '{}' && gh pr merge 7".format(self.tmp / "tree")))
        self.pr("fix/9-y", oid="0")
        self.assertIsNone(self.run_cmd("gh pr merge 9"))
        self.pr("someone/z", files=["lib/a.ts"], oid="0")
        self.assertIsNone(self.run_cmd("gh pr merge 9"))
        self.pr("someone/z", files=["app/a.tsx"], oid="0")
        self.assertIsNotNone(self.run_cmd("gh pr merge 9"))
        (self.tmp / "pr.json").unlink()
        self.assertIn("확인하지 못했습니다", self.run_cmd("gh pr merge 9"))

    def test_firebase_rules_go_out_first(self):
        self.ready("feat/1-x", "--left", "x")
        self.assertIsNotNone(self.run_cmd("firebase deploy"))
        self.assertIsNotNone(self.run_cmd("npx firebase deploy --only hosting,firestore"))
        self.assertIsNone(self.run_cmd("firebase deploy --only firestore:rules"))

    def test_merge_waits_for_the_security_go(self):
        self.branch("feat/1-x")
        self.write("lib/auth/session.ts", "export const a = 1\n")
        self.commit()
        self.pr("feat/1-x")
        self.assertIsNone(self.run_cmd(CREATE))
        self.assertIn("security-gate", self.run_cmd("gh pr merge 7"))
        review = "docs/security/reviews/1-auth/codex.md"
        self.write(review, "판정: NO-GO\n")
        self.assertIn("GO", self.cli("security", "--review", review, ok=False))
        self.write(review, "판정: GO\n")
        self.cli("security", "--review", review)
        self.commit()
        self.pr("feat/1-x")
        self.assertIsNone(self.run_cmd("gh pr merge 7"))
        self.write("lib/auth/session.ts", "export const a = 2\n")
        self.assertIn("security-gate", self.run_cmd("gh pr merge 7"))

    # where it is on
    def test_worktree_uses_its_own_branch(self):
        self.git("worktree", "add", "-q", "-b", "feat/8-w", str(self.tmp / "tree"))
        path = str(self.tmp / "tree" / "app" / "page.tsx")
        self.assertIn("feat/8-w", self.hook({"tool_name": "Edit", "tool_input": {"file_path": path}}))

    def test_one_copied_file_without_the_harness(self):
        (self.repo / ".harness/config.json").unlink()
        copy = self.repo / "tools/stage.py"
        copy.parent.mkdir()
        shutil.copy(STAGE, copy)
        self.commit()
        self.branch("feat/1-x")
        self.assertIsNone(self.edit())
        self.assertIn("Stage gate", self.edit("app/page.tsx", "--required", script=copy))
        self.assertIn("단계 관문", self.edit("app/page.tsx", "--required", "--lang", "ko", script=copy))
        self.cli("na", "plan", "--reason", "x", script=copy)
        self.cli("status", script=copy)
        other = self.tmp / "other"
        other.mkdir()
        self.git("init", "-q", "-b", "feat/z", cwd=other)
        self.assertIsNone(self.edit(str(other / "a.tsx"), "--required"), "not this project")

    def test_bad_input_is_ignored(self):
        self.branch("feat/1-x")
        for payload in ({}, {"tool_input": 1}, {"tool_input": {"file_path": 3}}, {"tool_input": {"command": 3}},
                        {"tool_input": {"file_path": "/nowhere/at/all.tsx"}}, {"hook_event_name": "UserPromptSubmit"}):
            with self.subTest(payload=payload):
                self.assertIsNone(self.hook(payload))
        proc = subprocess.run([sys.executable, str(STAGE), "hook"], input="nope", capture_output=True, text=True, env=self.env)
        self.assertEqual((proc.returncode, proc.stdout, proc.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
