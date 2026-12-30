"""Tests for scripts/gstack_gate.py. Run: python3 -m unittest discover -s tests"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GATE = ROOT / "scripts" / "gstack_gate.py"
CREATE = "gh pr create --title x --body x"
BIN = "~/.claude/skills/gstack/bin/"
PLAN = BIN + 'gstack-autoplan answer --out ".gstack/tmp/autoplan/1" --gate-rev 1 --reply "rec" --by human'
APPROVED = "APPROVED: gate_rev=1 as-is\nGSTACK_RESULT: skill=autoplan status=complete run=/r/1\n"
REVIEW = BIN + """gstack-review-log '{"skill":"review","status":"clean","issues_found":0,"completed":true}' --finish tok"""


class GstackGateTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name).resolve()
        self.repo = self.tmp / "repo"
        self.repo.mkdir()
        self.git("init", "-q", "-b", "main")
        self.git("remote", "add", "origin", "https://github.com/me/site.git")
        self.write("lib/a.ts", "old\n")
        self.config(True)
        self.commit()
        self.env = dict(os.environ, CLAUDE_PROJECT_DIR=str(self.repo))

    def tearDown(self):
        self._tmp.cleanup()

    # helpers
    def git(self, *args):
        proc = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.com", *args],
                              cwd=self.repo, capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout.strip()

    def write(self, rel, text):
        path = self.repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def config(self, on):
        self.write(".harness/config.json", json.dumps({"language": "ko", "workflow": {"gstackGate": on}}))

    def commit(self):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x")

    def branch(self, name, *start):
        self.git("checkout", "-q", "-b", name, *start)

    def cli(self, *args, ok=True):
        proc = subprocess.run([sys.executable, str(GATE), *args], cwd=self.repo, capture_output=True, text=True, env=self.env)
        self.assertEqual(proc.returncode, 0 if ok else 1, proc.stdout + proc.stderr)
        return proc.stdout + proc.stderr

    def hook(self, **payload):
        payload = dict({"cwd": str(self.repo), "hook_event_name": "PreToolUse"}, **payload)
        proc = subprocess.run([sys.executable, str(GATE), "hook"], input=json.dumps(payload),
                              capture_output=True, text=True, env=self.env, timeout=30)
        self.assertEqual((proc.returncode, proc.stderr), (0, ""))
        return json.loads(proc.stdout)["hookSpecificOutput"]["permissionDecisionReason"] if proc.stdout.strip() else None

    def edit(self, rel="lib/a.ts"):
        return self.hook(tool_name="Edit", tool_input={"file_path": str(self.repo / rel)})

    def run_cmd(self, command):
        return self.hook(tool_name="Bash", tool_input={"command": command})

    def ran(self, command, stdout=""):
        """A Bash command that succeeded."""
        self.assertIsNone(self.hook(hook_event_name="PostToolUse", tool_name="Bash", tool_input={"command": command},
                                    tool_response={"stdout": stdout, "stderr": ""}))

    # /autoplan before code
    def test_off_by_default(self):
        self.config(False)
        self.branch("feat/1-x")
        self.assertIsNone(self.edit())
        self.write("lib/a.ts", "new\n")
        self.assertIsNone(self.run_cmd(CREATE))

    def test_code_waits_for_autoplan(self):
        for name in ("feat/1-x", "design/2-x"):
            with self.subTest(branch=name):
                self.branch(name, "main")
                self.assertIn("/autoplan", self.edit())
                self.assertIsNone(self.edit("docs/plan.md"))
                self.ran(PLAN, "GATE_PENDING: p1 unanswered\nGSTACK_RESULT: skill=autoplan status=gate_pending run=/r/1\n")
                self.assertIsNotNone(self.edit(), "the plan is not approved yet")
                self.ran(PLAN, APPROVED)
                self.assertIsNone(self.edit())
                self.commit()

    def test_older_gstack(self):
        self.branch("feat/1-x")
        self.ran(BIN + """gstack-review-log '{"skill":"plan-eng-review","timestamp":"'"$T"'","status":"clean"}'""")
        self.assertIsNotNone(self.edit(), "one review on its own is not /autoplan")
        self.ran("T=1\n" + BIN + """gstack-review-log '{"skill":"plan-eng-review","timestamp":"'"$T"'","via":"autoplan"}'""")
        self.assertIsNone(self.edit())
        self.write("lib/a.ts", "new\n")
        self.ran(BIN + """gstack-review-log '{"skill":"review","timestamp":"T","status":"clean","commit":"abc"}'""")
        self.assertIsNone(self.run_cmd(CREATE))

    def test_text_that_only_mentions_a_review_does_not_count(self):
        self.branch("feat/1-x")
        self.ran("cat > notes.md <<'EOF'\n{}\nEOF".format(REVIEW))
        self.ran("cat notes.md | grep gstack-autoplan", APPROVED)
        self.assertIsNotNone(self.edit())
        self.assertIn("review:   none", self.cli("status"))

    def test_autoplan_before_the_branch_counts_once(self):
        self.ran(PLAN, APPROVED)
        self.assertIn("작업 브랜치", self.edit())
        self.branch("feat/1-x")
        self.assertIn("waiting", self.cli("status"))
        self.assertIsNone(self.edit())
        self.commit()
        self.branch("feat/2-y", "main")
        self.assertIsNotNone(self.edit())

    def test_autoplan_does_not_go_to_a_branch_that_was_already_under_way(self):
        self.branch("feat/1-x")
        self.write("lib/a.ts", "new\n")
        self.git("add", "-A")
        self.git("-c", "user.name=t", "commit", "-q", "-m", "x", "--date=2020-01-01T00:00:00Z")
        env = dict(os.environ, GIT_COMMITTER_DATE="2020-01-01T00:00:00Z")
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@e", "commit", "-q", "--amend", "--no-edit"],
                       cwd=self.repo, env=env, check=True)
        self.git("checkout", "-q", "main")
        self.ran(PLAN, APPROVED)
        self.git("checkout", "-q", "feat/1-x")
        self.assertIsNotNone(self.edit())

    def test_unnamed_branch_and_record(self):
        self.branch("lofo/x")
        self.assertIn("start --type", self.edit())
        self.branch("feat/1-x")
        self.assertIn("직접 고치지 않습니다", self.edit(".harness/work/feat-1-x.json"))

    # /review before a PR
    def test_pr_waits_for_a_review_of_the_current_code(self):
        self.branch("fix/1-x")
        self.assertIsNone(self.edit(), "a fix needs no /autoplan")
        self.assertIsNone(self.run_cmd(CREATE), "no code changed")
        self.write("lib/a.ts", "new\n")
        self.assertIn("/review", self.run_cmd(CREATE))
        self.ran(BIN + "gstack-review-log --start review", "tok")
        self.ran(REVIEW.replace("true", "false"))
        self.assertIn("기록이 없습니다", self.run_cmd(CREATE), "started or cut short is not done")
        before = self.git("status", "--porcelain")
        self.ran(REVIEW)
        self.assertEqual(self.git("status", "--porcelain"), before, "gstack compares the tree after a review")
        self.assertIsNone(self.run_cmd(CREATE))
        self.commit()
        self.write("README.md", "docs\n")
        self.assertIsNone(self.run_cmd(CREATE), "a commit or a document is not new code")
        self.write("lib/b.ts", "more\n")
        self.assertIn("코드가 바뀌었습니다", self.run_cmd(CREATE))
        self.ran(REVIEW)
        self.assertIsNone(self.run_cmd(CREATE))

    def test_code_written_around_the_hook_is_caught_at_the_pr(self):
        self.branch("feat/1-x")
        self.write("lib/a.ts", "new\n")
        self.ran(REVIEW)
        self.assertIn("/autoplan", self.run_cmd(CREATE))

    def test_ways_to_open_a_pr(self):
        self.branch("fix/1-x")
        self.write("lib/a.ts", "new\n")
        api = "gh api repos/me/site/pulls "
        for command in (CREATE, "git push && " + CREATE, "gh pr ready", api + "-f title=x -f head=fix/1-x -f base=main",
                        "gh api -X POST repos/me/site/pulls \\\n  --input body.json",
                        "gh api \\\n  repos/me/site/pulls \\\n  -f title=x"):
            with self.subTest(blocked=command):
                self.assertIsNotNone(self.run_cmd(command))
        for command in (CREATE + " --draft", CREATE + " --repo other/place", "gh pr ready --undo", "gh pr create --help",
                        'echo "' + CREATE + '"', "cat <<'EOF'\n" + CREATE + "\nEOF", api, api + "-X GET -f state=open",
                        api + "-f title=x -F draft=true", "gh api repos/me/site/pulls/3/comments -f body=x",
                        "gh api repos/other/place/pulls -f title=x"):
            with self.subTest(allowed=command):
                self.assertIsNone(self.run_cmd(command))
        tool = {"owner": "me", "repo": "site", "head": "fix/1-x", "base": "main"}
        name = "mcp__github__create_pull_request"
        self.assertIsNotNone(self.hook(tool_name=name, tool_input=tool))
        self.assertIsNone(self.hook(tool_name=name, tool_input=dict(tool, draft=True)))
        self.assertIsNone(self.hook(tool_name=name, tool_input=dict(tool, repo="other")))

    def test_pr_from_another_folder(self):
        self.git("worktree", "add", "-q", "-b", "fix/2-y", str(self.tmp / "tree"))
        (self.tmp / "tree/lib/a.ts").write_text("new\n", encoding="utf-8")
        head = CREATE + " --head fix/2-y"
        self.assertIn("fix/2-y", self.run_cmd(head))
        self.ran("cd '{}' && {}".format(self.tmp / "tree", REVIEW))
        self.assertIsNone(self.run_cmd(head))
        self.assertIn("git switch fix/3-z", self.run_cmd(CREATE + " --head fix/3-z"))

    # skipping
    def test_skip_needs_the_users_words(self):
        self.branch("feat/1-x")
        self.assertIn("--quote", self.cli("skip", "autoplan", "--reason", "urgent", ok=False))
        self.cli("skip", "autoplan", "--reason", "urgent", "--quote", "그냥 바로 해")
        self.assertIsNone(self.edit())
        self.write("lib/a.ts", "new\n")
        self.cli("skip", "review", "--reason", "urgent", "--quote", "리뷰는 됐어")
        self.assertIsNone(self.run_cmd(CREATE))
        self.write("lib/a.ts", "newer\n")
        self.assertIsNotNone(self.run_cmd(CREATE), "the permission covers the code it was given for")

    def test_bad_input_is_ignored(self):
        self.branch("feat/1-x")
        for payload in ({}, {"tool_input": 1}, {"tool_input": {"file_path": 3}}, {"tool_input": {"command": 3}},
                        {"hook_event_name": "PostToolUse", "tool_input": {"command": REVIEW}, "tool_response": 1}):
            with self.subTest(payload=payload):
                self.assertIsNone(self.hook(**payload))

    def test_hooks_are_registered(self):
        hooks = json.loads((ROOT / "hooks" / "hooks.json").read_text(encoding="utf-8"))["hooks"]
        found = {(event, entry["matcher"]) for event in ("PreToolUse", "PostToolUse") for entry in hooks[event]
                 if any("gstack_gate.py" in h["command"] for h in entry["hooks"])}
        self.assertEqual(found, {("PreToolUse", "Edit|Write|MultiEdit"), ("PreToolUse", "Bash"),
                                 ("PreToolUse", "mcp__.*__create_pull_request"), ("PostToolUse", "Bash")})


if __name__ == "__main__":
    unittest.main()
