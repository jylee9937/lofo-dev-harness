"""Tests for the CI review workflow. Run: python3 -m unittest discover -s tests"""
import copy
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples" / "nextjs-supabase-vercel.config.json").read_text(encoding="utf-8"))
SHA = "a" * 40

# Runs the verdict step the way actions/github-script does, with a fake GitHub.
RUNNER = r"""
const { script, job, review, draft, head, comments, broken } = JSON.parse(require('fs').readFileSync(0, 'utf8'));
process.env.REVIEW_JOB = job;
process.env.REVIEW = review;
const out = { failed: null, info: [], warnings: [], created: null, updated: null };
const core = {
  setFailed: (m) => { out.failed = m; }, info: (m) => out.info.push(m), warning: (m) => out.warnings.push(m),
  summary: { addRaw() { return this; }, async write() {} },
};
const context = {
  payload: { pull_request: { number: 7, draft, head: { sha: 'a'.repeat(40) } } },
  repo: { owner: 'o', repo: 'r' }, serverUrl: 'https://github.com', runId: 1,
};
const github = {
  paginate: async () => comments,
  rest: {
    pulls: { get: async () => ({ data: { head: { sha: head } } }) },
    issues: {
      listComments() {},
      createComment: async (a) => { if (broken) throw new Error('read-only token'); out.created = a.body; },
      updateComment: async (a) => { out.updated = [a.comment_id, a.body]; },
    },
  },
};
const AsyncFunction = (async () => {}).constructor;
new AsyncFunction('github', 'context', 'core', script)(github, context, core).then(() => console.log(JSON.stringify(out)));
"""


def config(**settings):
    cfg = copy.deepcopy(EXAMPLE)
    cfg["ciReview"] = {"enabled": True, **settings}
    return cfg


def finding(severity, **extra):
    return {"severity": severity, "file": "src/a.ts", "line": 3, "title": "t", "detail": "d", **extra}


class Workflow(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.project = Path(self._tmp.name)
        self.path = self.project / render.CI_REVIEW_REL

    def run_render(self, cfg, check=False):
        (self.project / ".harness").mkdir(exist_ok=True)
        (self.project / ".harness" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = render.run(self.project, check)
        return code, out.getvalue(), err.getvalue()

    def test_off_by_default(self):
        for cfg in (EXAMPLE, {**EXAMPLE, "ciReview": {"enabled": False}}):
            self.assertEqual(self.run_render(cfg)[0], 0)
            self.assertFalse(self.path.exists())
            for doc in ("AGENTS.md", "docs/dev-harness.md"):
                self.assertNotIn("claude-review", (self.project / doc).read_text(encoding="utf-8"))

    def test_on_writes_the_workflow_and_the_rules(self):
        for lang, language in (("ko", "Korean"), ("en", "English")):
            with self.subTest(lang=lang):
                self.assertEqual(self.run_render({**config(), "language": lang})[0], 0)
                text = self.path.read_text(encoding="utf-8")
                self.assertNotIn("@@", text)
                self.assertNotIn("--model", text)
                self.assertIn(f"detail in {language}", text)
                for doc in ("AGENTS.md", "docs/dev-harness.md"):
                    self.assertIn("claude-review", (self.project / doc).read_text(encoding="utf-8"))
        self.assertEqual(self.run_render({**config(), "language": "en"}, check=True)[0], 0)

    def test_a_stale_file_is_found_and_a_foreign_one_is_kept(self):
        self.run_render(config())
        code, out, _ = self.run_render(config(model="sonnet"), check=True)
        self.assertEqual(code, 1)
        self.assertIn("would be updated", out)
        self.path.write_text("name: mine\n", encoding="utf-8")
        code, _, err = self.run_render(config())
        self.assertEqual(code, 2)
        self.assertIn(render.CI_REVIEW_REL, err)
        self.assertEqual(self.path.read_text(encoding="utf-8"), "name: mine\n")

    def test_settings_reach_the_workflow(self):
        text = render.render_ci_review(config(model="claude-opus-5-5[1m]", allowedBots=["claude[bot]", "dependabot[bot]"]))
        self.assertIn('--model "claude-opus-5-5[1m]"\n', text)
        self.assertIn('allowed_bots: "claude[bot],dependabot[bot]"', text)

    def test_validation(self):
        self.assertEqual(render.validate(config(model="opus", allowedBots=["claude[bot]"])), [])
        for bad in ({}, {"enabled": "yes"}, {"enabled": True, "mode": "x"}, {"enabled": True, "model": 'a" --tools "Bash'},
                    {"enabled": True, "model": None}, {"enabled": True, "allowedBots": ["*"]},
                    {"enabled": True, "allowedBots": "claude[bot]"}, True):
            with self.subTest(bad=bad):
                errors = render.validate({**EXAMPLE, "ciReview": bad})
                self.assertTrue(errors and all("ciReview" in e for e in errors), errors)

    def test_the_reviewer_can_only_read(self):
        text = render.render_ci_review(config())
        review, gate = text.split("\n  claude-review:\n")
        self.assertNotIn("write", re.findall(r"permissions:\n((?:      .*\n)+)", review)[0])
        self.assertIn('--tools "Read,Grep,Glob"', review)
        self.assertIn("--restricted", review)
        self.assertIn("if: ${{ always() }}", gate)
        # Values from the pull request or the review reach scripts only through env.
        for block in re.findall(r"(?:run|script): \|\n((?:          .*\n|\n)+)", text):
            self.assertNotIn("${{", block)

    def test_schema_is_valid_json(self):
        schema = json.loads(re.search(r"--json-schema '(.+)'", render.render_ci_review(config())).group(1))
        self.assertEqual(schema["required"], ["verdict", "complete", "summary", "findings"])


@unittest.skipUnless(shutil.which("node"), "node is not installed")
class Verdict(unittest.TestCase):
    def run_step(self, review, job="success", lang="ko", draft=False, head=SHA, comments=(), broken=False):
        text = render.render_ci_review({**config(), "language": lang})
        script = textwrap.dedent(text.split("          script: |\n", 1)[1])
        raw = review if isinstance(review, str) else json.dumps(review)
        payload = {"script": script, "job": job, "review": raw, "draft": draft, "head": head,
                   "comments": list(comments), "broken": broken}
        proc = subprocess.run(["node", "-e", RUNNER], input=json.dumps(payload), capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    @staticmethod
    def review(verdict="GO", complete=True, findings=()):
        return {"verdict": verdict, "complete": complete, "summary": "s", "findings": list(findings)}

    def test_go_passes(self):
        out = self.run_step(self.review(findings=[finding("medium"), finding("low")]))
        self.assertIsNone(out["failed"])
        self.assertIn(f"판정: GO (head={SHA})", out["created"])
        self.assertIn("참고 (2)", out["created"])
        self.assertIn(f"VERDICT: GO (head={SHA})", self.run_step(self.review(), lang="en")["created"])

    def test_no_go_fails(self):
        cases = {
            "verdict": self.review("NO-GO"),
            "high finding under GO": self.review(findings=[finding("high")]),
            "critical finding under GO": self.review(findings=[finding("critical")]),
            "unknown severity": self.review(findings=[finding("urgent")]),
            "incomplete NO-GO": self.review("NO-GO", complete=False, findings=[finding("high")]),
        }
        for name, review in cases.items():
            with self.subTest(name):
                out = self.run_step(review)
                self.assertEqual(out["failed"], f"판정: NO-GO (head={SHA})")
                self.assertIn(out["failed"], out["created"])

    def test_no_verdict_fails(self):
        go = self.review()
        cases = {
            "empty": ("", "success"), "not json": ("GO", "success"), "null": ("null", "success"), "{}": ("{}", "success"),
            "no complete": ({k: v for k, v in go.items() if k != "complete"}, "success"),
            "no findings": ({k: v for k, v in go.items() if k != "findings"}, "success"),
            "bad finding": (self.review(findings=[None]), "success"),
            "incomplete": (self.review(complete=False), "success"),
            "failed job": (go, "failure"), "cancelled job": (go, "cancelled"), "skipped job": ("", "skipped"),
        }
        for name, (review, job) in cases.items():
            with self.subTest(name):
                out = self.run_step(review, job=job)
                self.assertEqual(out["failed"], f"판정: 없음 (head={SHA})")
                self.assertNotIn("판정: GO", out["created"])

    def test_draft_fails_without_a_comment(self):
        out = self.run_step("", job="skipped", draft=True)
        self.assertIn("초안", out["failed"])
        self.assertIsNone(out["created"])

    def test_one_comment_is_kept_up_to_date(self):
        marker = "<!-- lofo-dev-harness:ci-review -->\nold"
        comments = [{"id": 1, "body": marker, "user": {"login": "someone"}},
                    {"id": 2, "body": marker, "user": {"login": "github-actions[bot]"}}]
        out = self.run_step(self.review(), comments=comments)
        self.assertEqual(out["updated"][0], 2)
        self.assertIsNone(out["created"])

    def test_an_old_commit_does_not_overwrite_the_comment(self):
        out = self.run_step("", job="cancelled", head="b" * 40)
        self.assertIsNone(out["created"])
        self.assertTrue(out["failed"])

    def test_a_comment_failure_does_not_change_the_verdict(self):
        self.assertIsNone(self.run_step(self.review(), broken=True)["failed"])
        out = self.run_step(self.review("NO-GO"), broken=True)
        self.assertIn("NO-GO", out["failed"])
        self.assertTrue(out["warnings"])

    def test_review_text_cannot_notify_or_inject(self):
        out = self.run_step(self.review(findings=[finding("low", title="@someone <!-- x", file="a`b\nc")]))
        self.assertNotIn("@someone", out["created"])
        self.assertEqual(out["created"].count("<!--"), 1)
        self.assertIn("`a b c:3`", out["created"])


if __name__ == "__main__":
    unittest.main()
