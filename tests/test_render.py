"""Tests for scripts/render.py. Run: python3 -m unittest discover -s tests"""
import copy
import io
import itertools
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import render  # noqa: E402

EXAMPLE = json.loads((ROOT / "examples" / "nextjs-supabase-vercel.config.json").read_text(encoding="utf-8"))
AUTONOMOUS = json.loads((ROOT / "examples" / "autonomous.config.json").read_text(encoding="utf-8"))


class ProjectTestCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name)
        (self.project / ".harness").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def write_config(self, cfg):
        (self.project / ".harness" / "config.json").write_text(json.dumps(cfg), encoding="utf-8")

    def run_render(self, check=False):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = render.run(self.project, check)
        return code, out.getvalue(), err.getvalue()

    def read(self, rel):
        return (self.project / rel).read_text(encoding="utf-8")


class RenderBasics(ProjectTestCase):
    def test_creates_all_files_from_example(self):
        self.write_config(EXAMPLE)
        code, out, err = self.run_render()
        self.assertEqual(code, 0, err)
        for rel in ("AGENTS.md", "CLAUDE.md", "docs/dev-harness.md", ".gitignore"):
            self.assertIn(f"created            {rel}", out)
        agents = self.read("AGENTS.md")
        self.assertTrue(agents.startswith(render.START))
        self.assertIn(render.END, agents)
        self.assertIn("pnpm lint && pnpm typecheck && pnpm build", agents)
        self.assertNotIn("gpt-", agents, "model names must stay in config.json only")
        self.assertEqual(self.read("CLAUDE.md"), "@AGENTS.md\n")
        self.assertIn(".harness/config.local.json", self.read(".gitignore"))
        self.assertIn("*.wireflow.html", self.read(".gitignore"))
        doc = self.read("docs/dev-harness.md")
        self.assertIn("/lofo-dev-harness:wireflow", doc)
        self.assertIn("Figma에 같은 화면, 화살표, 검토 표시를 그린다", doc)
        self.assertIn("### 보안 관문", doc)
        self.assertIn("판정은 Codex가 내린다", doc)
        self.assertIn("Codex 대신 검토했다는 사실을 검토 기록과 PR 본문에 적고", doc)
        self.assertIn("`docs/security/reviews/<날짜>-<이름>/`", doc)
        self.assertIn("/lofo-dev-harness:security-gate", self.read("AGENTS.md"))

    def test_field_lessons_reach_agents_and_doc(self):
        # Rules learned from the first project built with the harness.
        self.write_config(EXAMPLE)
        self.assertEqual(self.run_render()[0], 0)
        agents = self.read("AGENTS.md")
        self.assertIn("처음부터 끝까지 한국어로 쓴다", agents)
        self.assertIn("대화 요약 뒤에는 보고를 쓰기 전에 언어를 다시 확인한다", agents)
        self.assertIn("마지막 코드로 돌린 결과만 '통과'로 보고한다", agents)
        self.assertIn("`.harness/handoff.md`의 START HERE에 한 줄 남긴다", agents)
        doc = self.read("docs/dev-harness.md")
        self.assertIn("`< /dev/null`", doc)
        self.assertIn("대략 20줄 이하", doc)
        self.assertIn("흐름 파일로 UX 검토를 다시 한다", doc)
        self.assertIn("처음 쓰는 사람처럼 돌아보게", doc)
        self.assertIn("병합하거나 배포할 때마다 START HERE에 한 줄", doc)
        self.assertIn("`/lofo-dev-harness:correct`로 다시 나지 않게 막는 장치", doc)
        cfg = copy.deepcopy(EXAMPLE)
        cfg["language"] = "en"
        self.write_config(cfg)
        self.assertEqual(self.run_render()[0], 0)
        agents = self.read("AGENTS.md")
        self.assertIn("in plain English from start to finish", agents)
        self.assertIn("passing only from a run on the final code", agents)
        self.assertIn("close its input (`< /dev/null`)", self.read("docs/dev-harness.md"))

    def test_rerun_is_idempotent_and_check_reports(self):
        self.write_config(EXAMPLE)
        self.assertEqual(self.run_render(check=True)[0], 1)
        self.assertEqual(self.run_render()[0], 0)
        code, out, _ = self.run_render()
        self.assertEqual(code, 0)
        self.assertEqual(out.count("unchanged"), 4)
        self.assertEqual(self.run_render(check=True)[0], 0)

    def test_check_writes_nothing(self):
        self.write_config(EXAMPLE)
        self.run_render(check=True)
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_custom_doc_path(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["docs"]["devHarness"] = "docs/개발-하네스.md"
        self.write_config(cfg)
        self.assertEqual(self.run_render()[0], 0)
        self.assertTrue((self.project / "docs" / "개발-하네스.md").is_file())
        self.assertIn("`docs/개발-하네스.md`", self.read("AGENTS.md"))


class PreservesUserContent(ProjectTestCase):
    def test_inserts_block_above_existing_agents_md(self):
        self.write_config(EXAMPLE)
        (self.project / "AGENTS.md").write_text("# My project\n\nKeep me.\n", encoding="utf-8")
        code, out, _ = self.run_render()
        self.assertEqual(code, 0)
        self.assertIn("inserted           AGENTS.md", out)
        agents = self.read("AGENTS.md")
        self.assertTrue(agents.startswith(render.START))
        self.assertTrue(agents.rstrip().endswith("Keep me."))

    def test_edits_inside_block_are_replaced_outside_kept(self):
        self.write_config(EXAMPLE)
        self.run_render()
        agents = self.read("AGENTS.md")
        tampered = agents.replace("## 완료 기준", "## 완료 기준 (edited)") + "\nMy own rule.\n"
        (self.project / "AGENTS.md").write_text(tampered, encoding="utf-8")
        code, out, _ = self.run_render()
        self.assertEqual(code, 0)
        self.assertIn("updated            AGENTS.md", out)
        result = self.read("AGENTS.md")
        self.assertNotIn("(edited)", result)
        self.assertIn("My own rule.", result)

    def test_claude_md_gets_import_prepended(self):
        self.write_config(EXAMPLE)
        (self.project / "CLAUDE.md").write_text("Some notes.\n", encoding="utf-8")
        self.run_render()
        self.assertEqual(self.read("CLAUDE.md"), "@AGENTS.md\n\nSome notes.\n")

    def test_claude_md_with_import_is_untouched(self):
        self.write_config(EXAMPLE)
        (self.project / "CLAUDE.md").write_text("Intro\n@AGENTS.md\nMore\n", encoding="utf-8")
        code, out, _ = self.run_render()
        self.assertIn("unchanged          CLAUDE.md", out)
        self.assertEqual(self.read("CLAUDE.md"), "Intro\n@AGENTS.md\nMore\n")

    def test_gitignore_without_trailing_newline(self):
        self.write_config(EXAMPLE)
        (self.project / ".gitignore").write_text("node_modules", encoding="utf-8")
        self.run_render()
        lines = self.read(".gitignore").splitlines()
        self.assertEqual(lines[0], "node_modules")
        self.assertIn(".harness/config.local.json", lines)
        self.assertIn(".harness/local/", lines)


class Errors(ProjectTestCase):
    def test_missing_config(self):
        code, _, err = self.run_render()
        self.assertEqual(code, 2)
        self.assertIn("not found", err)

    def test_invalid_json(self):
        (self.project / ".harness" / "config.json").write_text("{nope", encoding="utf-8")
        code, _, err = self.run_render()
        self.assertEqual(code, 2)
        self.assertIn("not valid JSON", err)

    def test_invalid_config_lists_errors_and_writes_nothing(self):
        cfg = copy.deepcopy(EXAMPLE)
        del cfg["models"]["codex"]["model"]
        cfg["stack"]["db"] = "mongodb"
        cfg["extra"] = True
        self.write_config(cfg)
        code, _, err = self.run_render()
        self.assertEqual(code, 2)
        self.assertIn("models.codex.model", err)
        self.assertIn("stack.db", err)
        self.assertIn("extra: unknown top-level key", err)
        self.assertFalse((self.project / "AGENTS.md").exists())

    def test_autonomous_requires_block(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["mode"] = "autonomous"
        self.write_config(cfg)
        code, _, err = self.run_render()
        self.assertEqual(code, 2)
        self.assertIn("autonomous: required", err)

    def test_doc_path_outside_project_is_refused(self):
        for bad in ("../outside.md", "docs/../../outside.md", "/tmp/outside.md"):
            with self.subTest(path=bad):
                cfg = copy.deepcopy(EXAMPLE)
                cfg["docs"]["devHarness"] = bad
                self.write_config(cfg)
                code, _, err = self.run_render()
                self.assertEqual(code, 2)
                self.assertIn("inside the project", err)
                self.assertFalse((self.project.parent / "outside.md").exists())
                self.assertFalse((self.project / "AGENTS.md").exists())

    def test_single_marker_is_refused(self):
        self.write_config(EXAMPLE)
        (self.project / "AGENTS.md").write_text(f"{render.START}\nhalf a block\n", encoding="utf-8")
        code, _, err = self.run_render()
        self.assertEqual(code, 2)
        self.assertIn("AGENTS.md", err)
        self.assertEqual(self.read("AGENTS.md"), f"{render.START}\nhalf a block\n")


class Variants(ProjectTestCase):
    def test_generic_presets_and_solo_mode_en(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg.update(language="en")
        cfg["stack"].update(framework="other", db="postgres", hosting="gcp", packageManager="npm")
        cfg["models"]["codex"] = {"enabled": False}
        cfg.pop("e2e")
        cfg.pop("codexRouting")
        cfg["integrations"] = {"notes": "none", "design": "none", "gstack": False, "tasks": "none"}
        self.write_config(cfg)
        code, _, err = self.run_render()
        self.assertEqual(code, 0, err)
        doc = self.read("docs/dev-harness.md")
        self.assertIn("There is no preset for this framework yet", doc)
        self.assertIn("There is no preset for this database or backend yet", doc)
        self.assertIn("There is no preset for this hosting environment yet", doc)
        self.assertIn("This project does not use Codex", doc)
        self.assertIn("PostgreSQL", doc)
        self.assertIn("Google Cloud", doc)
        self.assertIn("not configured yet", doc)
        self.assertIn("No integrations configured", doc)
        self.assertIn("No design tool: review on the HTML board.", doc)
        self.assertIn("A Claude independent reviewer who did not write the change gives the verdict", doc)
        self.assertNotIn("If Codex cannot review", doc)
        self.assertIn("`design/flows/*.flow.json`", self.read("AGENTS.md"))
        self.assertIn("`npm run dev`", self.read("AGENTS.md"))
        self.assertNotIn("codex-delegate", self.read("AGENTS.md"))

    def test_security_substitute_policies(self):
        for policy, text in (("wait", "Codex를 쓸 수 있을 때까지 병합·배포를 미룬다"),
                             ("allow", "Claude 독립 검토자의 GO로 진행한다")):
            cfg = copy.deepcopy(EXAMPLE)
            cfg["security"]["substitute"] = policy
            with self.subTest(policy=policy):
                self.assertIn(text, render.render_documents(cfg)["doc_block"])
        cfg = copy.deepcopy(EXAMPLE)
        cfg["security"] = {"substitute": "sometimes", "auditLevel": "severe", "sensitive": ["(unclosed"]}
        errors = "\n".join(render.validate(cfg))
        self.assertIn("security.substitute", errors)
        self.assertIn("security.auditLevel", errors)
        self.assertIn("security.sensitive[0]", errors)
        cfg = copy.deepcopy(EXAMPLE)
        cfg.pop("security")
        doc = render.render_documents(cfg)["doc_block"]
        self.assertIn("Claude 독립 검토자의 GO로 진행한다", doc, "allow is the default")
        self.assertIn("작성자의 결론은 넘기지 않는다", doc)
        self.assertIn("한도가 풀리면 같은 지시문으로 Codex 재검토", doc)
        self.assertIn("Codex 대신 검토했다는 사실과 이유를 PR 본문에 적는다", doc)
        cfg["security"] = {"substitute": "hold"}
        self.assertIn("'임시 GO'", render.render_documents(cfg)["doc_block"])

    def test_design_system_astryx(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["designSystem"] = {"library": "astryx", "theme": "neutral"}
        docs = render.render_documents(cfg)
        agents, doc = docs["agents_block"], docs["doc_block"]
        self.assertIn("- 스택: Next.js · Supabase · Vercel · pnpm · Astryx", agents)
        self.assertIn("5. `design/system.md`", agents)
        self.assertIn("`pnpm exec astryx search <키워드>`", agents)
        self.assertIn("### 디자인 시스템: Astryx", doc)
        self.assertIn("테마: `neutral`", doc)
        self.assertIn("--agent-docs-path AGENTS.md", doc)
        self.assertIn("화면은 Astryx의 컴포넌트로 짠다", doc)

    def test_design_system_cli_follows_package_manager(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["designSystem"] = {"library": "astryx"}
        for pm, cli in (("npm", "npx @astryxdesign/cli"), ("bun", "bunx @astryxdesign/cli"), ("yarn", "yarn astryx")):
            cfg["stack"]["packageManager"] = pm
            with self.subTest(pm=pm):
                doc = render.render_documents(cfg)["doc_block"]
                self.assertIn(f"`{cli} doctor`", doc)
                self.assertNotIn("`npx astryx ", doc, "the unscoped name runs an unrelated package")
                self.assertIn("아직 정하지 않음", doc, "missing theme says so")

    def test_design_system_shadcn_other_and_none(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["language"] = "en"
        cfg["stack"]["packageManager"] = "npm"
        cfg["designSystem"] = {"library": "shadcn", "preset": "nova", "doc": "docs/ui.md"}
        docs = render.render_documents(cfg)
        self.assertIn("### Design system: shadcn/ui", docs["doc_block"])
        self.assertIn("Preset: `nova`", docs["doc_block"])
        self.assertIn("`npx shadcn@latest info --json`", docs["doc_block"])
        self.assertIn("5. `docs/ui.md`", docs["agents_block"])
        self.assertIn("`npx shadcn@latest add <name>`", docs["agents_block"])

        cfg["designSystem"] = {"library": "other", "name": "Mantine"}
        docs = render.render_documents(cfg)
        self.assertIn("### Design system: Mantine", docs["doc_block"])
        self.assertIn("There is no preset for this design system yet", docs["doc_block"])
        self.assertIn("· npm · Mantine", docs["agents_block"])

        for design_system in ({"library": "none"}, None):
            if design_system is None:
                cfg.pop("designSystem")
            else:
                cfg["designSystem"] = design_system
            with self.subTest(design_system=design_system):
                docs = render.render_documents(cfg)
                self.assertIn("No design system has been chosen yet", docs["doc_block"])
                self.assertNotIn("design/system.md", docs["agents_block"])
                self.assertIn("- Stack: Next.js · Supabase · Vercel · npm\n", docs["agents_block"])

    def test_design_system_validation(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["designSystem"] = {"library": "bootstrap", "theme": "", "color": "red", "doc": "../outside.md"}
        errors = "\n".join(render.validate(cfg))
        self.assertIn("designSystem.library", errors)
        self.assertIn("designSystem.theme", errors)
        self.assertIn("designSystem.color: unknown key", errors)
        self.assertIn("designSystem.doc: must be a path inside the project", errors)
        cfg["designSystem"] = "astryx"
        self.assertIn("designSystem: must be an object", render.validate(cfg))

    def test_every_design_system_renders_cleanly(self):
        for lang, library, pm in itertools.product(render.LANGS, render.UI_LIBRARIES, render.PACKAGE_MANAGERS):
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            cfg["stack"]["packageManager"] = pm
            cfg["designSystem"] = {"library": library}
            with self.subTest(lang=lang, library=library, pm=pm):
                self.assertEqual(render.validate(cfg), [])
                for text in render.render_documents(cfg).values():
                    self.assertNotIn("{{", text)
                    self.assertNotIn("\n\n\n", text)

    def test_design_source_flow_then_tool(self):
        cfg = copy.deepcopy(EXAMPLE)  # Figma, designSource left out = flow
        docs = render.render_documents(cfg)
        agents, doc = docs["agents_block"], docs["doc_block"]
        self.assertIn("지금은 흐름 파일이 화면 설계의 정본이다. Figma에는 같은 화면을 따라 그린다.", doc)
        self.assertIn("`integrations.designSource`를 `\"tool\"`로 바꾼다", doc)
        self.assertIn("Figma에 같은 화면, 화살표, 검토 표시를 그린다", doc)
        self.assertIn("디자인 도구: Figma. 지금은 흐름 파일을 따라 그리고", doc)
        self.assertNotIn("정본은 Figma 파일이다", agents)

        cfg["integrations"]["designSource"] = "tool"
        self.assertEqual(render.validate(cfg), [])
        docs = render.render_documents(cfg)
        agents, doc = docs["agents_block"], docs["doc_block"]
        self.assertIn("화면 모양·배치·흐름의 정본은 Figma 파일이다. 바꿀 때는 Figma에서 먼저 고치고", agents)
        self.assertIn("**화면 모양·배치·흐름의 정본은 Figma 파일이다.**", doc)
        self.assertIn("\"시안·흐름 파일 맞춤 남음\"", doc)
        self.assertIn("디자인 정본: Figma. 화면 모양·배치·흐름은 Figma에서 먼저 고친다", doc)
        self.assertNotIn("Figma에 같은 화면, 화살표, 검토 표시를 그린다", doc, "no mirroring once the tool leads")

        cfg["language"] = "en"
        cfg["integrations"]["design"] = "other"
        docs = render.render_documents(cfg)
        self.assertIn("The source of truth for how screens look, are laid out and flow is the design tool.",
                      docs["agents_block"])

    def test_design_source_validation_and_no_tool(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["integrations"]["designSource"] = "figma"
        self.assertIn("integrations.designSource", "\n".join(render.validate(cfg)))
        cfg["integrations"] = {"design": "none", "designSource": "tool"}
        self.assertIn("integrations.designSource: 'tool' needs integrations.design", "\n".join(render.validate(cfg)))
        cfg["integrations"] = {"design": "none"}
        doc = render.render_documents(cfg)["doc_block"]
        self.assertIn("- 지금은 흐름 파일이 화면 설계의 정본이다.\n", doc)
        self.assertNotIn("시안을 그리기 시작하면", doc)

    def test_every_design_source_renders_cleanly(self):
        for lang, design, source in itertools.product(render.LANGS, render.DESIGNS, render.DESIGN_SOURCES):
            if design == "none" and source == "tool":
                continue
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            cfg["integrations"] = {"design": design, "designSource": source}
            with self.subTest(lang=lang, design=design, source=source):
                self.assertEqual(render.validate(cfg), [])
                for text in render.render_documents(cfg).values():
                    self.assertNotIn("{{", text)
                    self.assertNotIn("\n\n\n", text)

    def test_vite_firebase_presets_and_operations(self):
        cfg = copy.deepcopy(EXAMPLE)
        cfg["stack"].update(framework="vite", db="firebase")
        docs = render.render_documents(cfg)
        agents, doc = docs["agents_block"], docs["doc_block"]
        self.assertIn("- 스택: Vite · Firebase · Vercel · pnpm", agents)
        self.assertIn("### 프레임워크: Vite", doc)
        self.assertIn("`VITE_`로 시작하는 환경 변수는", doc)
        self.assertIn("`vite --port 3100 --strictPort`", doc)
        self.assertIn("### DB·백엔드: Firebase", doc)
        self.assertIn("`demo-`로 시작하는 프로젝트 ID", doc)
        self.assertIn("`firebase deploy --only database`", doc)
        self.assertNotIn("이 DB·백엔드용 프리셋은 아직 없다", doc)
        # Deploys and operations, for every stack
        self.assertIn("## 9. 배포와 운영", doc)
        self.assertIn("**DB 쪽 먼저**", doc)
        self.assertIn("`docs/plans/<날짜>-feedback.md`", doc)
        self.assertIn("### 마무리 (행사·서비스 종료)", doc)
        self.assertIn("## 10. 함께 쓰는 도구", doc)
        self.assertIn("`pause_project`", doc)
        cfg["language"] = "en"
        doc = render.render_documents(cfg)["doc_block"]
        self.assertIn("## 9. Deploys and operations", doc)
        self.assertIn("Use a project ID that starts with `demo-`", doc)
        self.assertIn("Run QA with `vite --port 3100 --strictPort`", doc)

    def test_feedback_plan_templates_match(self):
        heads = {}
        for lang in render.LANGS:
            text = (ROOT / "templates" / lang / "feedback-plan.md").read_text(encoding="utf-8")
            heads[lang] = [line for line in text.splitlines() if line.startswith("## ")]
            self.assertIn("D<", text)
        self.assertEqual(len(heads["ko"]), len(heads["en"]))
        self.assertEqual(len(heads["ko"]), 4)

    def test_issue_first_workflow(self):
        cfg = copy.deepcopy(EXAMPLE)
        docs = render.render_documents(cfg)
        self.assertNotIn("이슈부터", docs["agents_block"])
        self.assertNotIn("### 이슈로 일하기", docs["doc_block"])
        cfg["workflow"] = {"issueFirst": True}
        self.assertEqual(render.validate(cfg), [])
        docs = render.render_documents(cfg)
        self.assertIn("새 작업은 저장소 이슈부터 만들고(한국어로)", docs["agents_block"])
        self.assertIn("`Closes #<번호>`", docs["agents_block"])
        doc = docs["doc_block"]
        self.assertIn("이슈 만들기(또는 고르기)\n  → main 최신화", doc)
        self.assertIn("### 이슈로 일하기", doc)
        self.assertIn("**이슈 하나 = 브랜치 하나 = PR 하나.**", doc)
        cfg["language"] = "en"
        docs = render.render_documents(cfg)
        self.assertIn("New work starts as a repository issue", docs["agents_block"])
        self.assertIn("### Working from issues", docs["doc_block"])
        for bad, message in (({"issueFirst": "yes"}, "workflow.issueFirst"), ({"tickets": True}, "workflow.tickets: unknown key"),
                             ("on", "workflow: must be an object")):
            cfg["workflow"] = bad
            with self.subTest(bad=bad):
                self.assertIn(message, "\n".join(render.validate(cfg)))

    def test_epics_and_ready_issues(self):
        labels = {"ko": ["준비됨", "진행 중", "결정 필요", "확인 대기"], "en": ["ready", "in progress", "needs decision", "in review"]}
        skill = (ROOT / "skills" / "start-task" / "SKILL.md").read_text(encoding="utf-8")
        for lang in render.LANGS:
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            off = render.render_documents(cfg)
            self.assertNotIn("epic:", off["doc_block"])
            self.assertNotIn(f"`{labels[lang][0]}`", off["agents_block"])
            cfg["workflow"] = {"issueFirst": True}
            docs = render.render_documents(cfg)
            self.assertIn("`epic: <", docs["doc_block"])
            self.assertIn(f"`{labels[lang][0]}`", docs["agents_block"])
            for label in labels[lang]:
                with self.subTest(label=label):
                    self.assertIn(f"  - `{label}`", docs["doc_block"])
                    self.assertIn(f"`{label}`", skill, "start-task sets the same labels as the rules")

    def test_stage_gate(self):
        for lang, order, gate in (("ko", "### 작업 종류별 순서", "### 단계 관문"),
                                  ("en", "### Order by type of work", "### Stage gate")):
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            docs = render.render_documents(cfg)
            self.assertIn(order, docs["doc_block"], "the order holds with or without the hook")
            self.assertNotIn(gate, docs["doc_block"])
            self.assertNotIn(".harness/work/", docs["agents_block"])
            cfg["workflow"] = {"stageGate": True, "screenCode": [r"^app/.*\\.dart$"]}
            self.assertEqual(render.validate(cfg), [])
            docs = render.render_documents(cfg)
            self.assertIn(gate, docs["doc_block"])
            self.assertIn(".harness/work/", docs["agents_block"])
        for bad, message in (({"stageGate": 1}, "workflow.stageGate"), ({"screenCode": "x"}, "workflow.screenCode: must"),
                             ({"screenCode": ["("]}, "workflow.screenCode[0]")):
            cfg["workflow"] = bad
            with self.subTest(bad=bad):
                self.assertIn(message, "\n".join(render.validate(cfg)))

    def test_gstack_gate(self):
        for lang, gate in (("ko", "### gstack 관문"), ("en", "### gstack gate")):
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            docs = render.render_documents(cfg)
            self.assertNotIn(gate, docs["doc_block"])
            self.assertNotIn("/autoplan", docs["agents_block"] + docs["doc_block"])
            cfg["workflow"] = {"gstackGate": True}
            self.assertEqual(render.validate(cfg), [])
            docs = render.render_documents(cfg)
            self.assertIn(gate, docs["doc_block"])
            self.assertIn("/autoplan", docs["agents_block"])
        cfg["integrations"]["gstack"] = False
        self.assertIn("needs integrations.gstack", "\n".join(render.validate(cfg)))

    def test_bug_flow(self):
        for lang, head, kinds, step in (("ko", "### 버그가 들어왔을 때", "버그는 고치기 전에 분류한다", "재현과 분류"),
                                        ("en", "### When a bug comes in", "Classify a bug before fixing it", "Reproduce and classify")):
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            docs = render.render_documents(cfg)
            section = docs["doc_block"].split(head + "\n")[1].split("\n### ")[0]
            for branch in ("`fix`", "`feat`", "`design`"):
                self.assertIn(branch, section)
            self.assertIn(kinds, docs["agents_block"])
            text = (ROOT / "templates" / lang / "issue.md").read_text(encoding="utf-8")
            todo = [line for line in text.split("\n# fix\n")[1].split("\n# chore\n")[0].splitlines() if line.startswith("- [ ]")]
            self.assertIn(step, todo[0], "a bug is classified before anything else")

    def test_issue_templates_match_the_rules(self):
        always = {
            "ko": {"epic": ["목표", "정한 것", "끝난 기준", "이슈 순서"],
                   "feat": ["목표", "정한 것", "끝난 기준", "할 일"],
                   "design": ["바꾸고 싶은 것", "정한 것", "끝난 기준", "할 일"],
                   "fix": ["무슨 일이 있었나", "다시 일으키는 방법", "기대한 동작", "할 일"],
                   "chore": ["왜 필요한가", "바꿀 것", "할 일"]},
            "en": {"epic": ["Goal", "Decided", "Done when", "Issue order"],
                   "feat": ["Goal", "Decided", "Done when", "To do"],
                   "design": ["What should look different", "Decided", "Done when", "To do"],
                   "fix": ["What happened", "Steps to reproduce", "Expected behavior", "To do"],
                   "chore": ["Why it is needed", "What to change", "To do"]},
        }
        shape = {}
        for lang in render.LANGS:
            text = (ROOT / "templates" / lang / "issue.md").read_text(encoding="utf-8")
            kinds, todos, kind = {}, {}, None
            for line in text.splitlines():
                if line.startswith("# "):
                    kind = line[2:]
                    kinds[kind], todos[kind] = [], 0
                elif line.startswith("## "):
                    kinds[kind].append(line[3:])
                elif line.startswith("- [ ] "):
                    todos[kind] += 1
            self.assertEqual({k: [h for h in v if not h.endswith(")")] for k, v in kinds.items()}, always[lang])
            shape[lang] = {k: ([h.endswith(")") for h in v], todos[k]) for k, v in kinds.items()}
            cfg = copy.deepcopy(EXAMPLE)
            cfg["language"] = lang
            cfg["workflow"] = {"issueFirst": True}
            doc = render.render_documents(cfg)["doc_block"]
            for heads in always[lang].values():
                self.assertIn(" → ".join(heads), doc)
            screen, visual = {"ko": ("화면 설계", "디자인"), "en": ("Screen design", "Visual design")}[lang]
            self.assertLess(text.index(f"- [ ] {screen}:"), text.index(f"- [ ] {visual}:"))
        self.assertEqual(shape["ko"], shape["en"])

    def test_pr_templates_match_the_rules(self):
        always = {
            "ko": {"feat": ["왜", "바뀐 것", "확인"], "design": ["왜", "바뀐 화면", "시안 대조", "확인"], "fix": ["문제", "고친 방법", "확인"], "chore": ["왜", "바뀐 것", "확인"]},
            "en": {"feat": ["Why", "What changed", "Verification"],
                   "design": ["Why", "Changed screens", "Design comparison", "Verification"], "fix": ["Problem", "Change", "Verification"],
                   "chore": ["Why", "What changed", "Verification"]},
        }
        shape = {}
        for lang in render.LANGS:
            text = (ROOT / "templates" / lang / "pr.md").read_text(encoding="utf-8")
            kinds, kind = {}, None
            for line in text.splitlines():
                if line.startswith("# "):
                    kind = kinds.setdefault(line[2:], [])
                elif line.startswith("## "):
                    kind.append(line[3:])
            self.assertEqual({k: [h for h in v if not h.endswith(")")] for k, v in kinds.items()}, always[lang])
            shape[lang] = {k: [h.endswith(")") for h in v] for k, v in kinds.items()}
            for issue_first in (True, False):
                cfg = copy.deepcopy(EXAMPLE)
                cfg["language"] = lang
                cfg["workflow"] = {"issueFirst": issue_first}
                docs = render.render_documents(cfg)
                for heads in always[lang].values():
                    self.assertIn(" → ".join(heads), docs["agents_block"])
                    self.assertIn(" → ".join(heads), docs["doc_block"])
        self.assertEqual(shape["ko"], shape["en"])

    def test_autonomous_example_renders_coming_soon(self):
        self.write_config(AUTONOMOUS)
        code, _, err = self.run_render()
        self.assertEqual(code, 0, err)
        self.assertIn("coming soon", self.read("docs/dev-harness.md"))

    def test_every_combination_renders_cleanly(self):
        combos = itertools.product(
            render.LANGS, render.MODES, ("nextjs", "vite", "other"), render.DBS, render.HOSTINGS, (True, False)
        )
        for lang, mode, framework, db, hosting, codex in combos:
            cfg = copy.deepcopy(AUTONOMOUS if mode == "autonomous" else EXAMPLE)
            cfg["language"] = lang
            cfg["stack"].update(framework=framework, db=db, hosting=hosting)
            cfg["models"]["codex"] = (
                {"enabled": True, "model": "m", "effort": "xhigh"} if codex else {"enabled": False}
            )
            with self.subTest(lang=lang, mode=mode, framework=framework, db=db, hosting=hosting, codex=codex):
                self.assertEqual(render.validate(cfg), [])
                docs = render.render_documents(cfg)
                for key in ("agents_block", "doc_block"):
                    text = docs[key]
                    self.assertNotIn("{{", text)
                    self.assertNotIn("\n\n\n", text)
                    self.assertEqual(text.count(render.START), 1)


class TemplateParity(unittest.TestCase):
    def test_both_languages_have_the_same_templates(self):
        def names(lang):
            base = ROOT / "templates" / lang
            return sorted(str(p.relative_to(base)) for p in base.rglob("*.md"))

        self.assertEqual(names("ko"), names("en"))


if __name__ == "__main__":
    unittest.main()
