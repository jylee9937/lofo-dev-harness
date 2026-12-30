#!/usr/bin/env python3
"""gstack gate: no code before /autoplan is approved, no pull request before /review has seen the current code.

On with "workflow": {"gstackGate": true} in .harness/config.json. Needs gstack (installed separately)
and stage.py next to this file.

Hook (hook):
  PostToolUse on Bash   records a review when gstack's own closing command succeeds:
    /autoplan  `gstack-autoplan ...` ends with "GSTACK_RESULT: skill=autoplan status=complete" (the plan is
               approved), or, before gstack-autoplan existed, `gstack-review-log` with "via":"autoplan"
    /review    `gstack-review-log` with "skill":"review", unless it says "completed":false
  PreToolUse            blocks
    Edit|Write|MultiEdit                       code on feat and design branches without /autoplan
    Bash, mcp__*__create_pull_request          a PR (not a draft) whose code /review has not seen
  fix and chore branches need /review only.

Commands (run inside the repository, on the work branch):
  status                                          what has run and what is missing
  skip autoplan|review --reason R --quote Q       the user allowed going on without it (review: for the current code)

Where it is kept: /autoplan in the work record (.harness/work/<branch>.json, committed). /review, and an
/autoplan that ran before the work branch existed, in <git dir>/lofo-dev-harness/gstack.json: gstack compares
the working tree before and after a review, so recording one must not change a file in it.

Limits: this proves that the review ran to its end, not that its findings were handled well. Edits by Codex,
people or shell commands are seen only at the PR. Standard library only, Python 3.8+.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import stage  # noqa: E402

REVIEWS = ("autoplan", "review")
CODE = [r"\.(tsx?|jsx?|mjs|cjs|mts|cts|vue|svelte|astro|css|scss|sass|less|html|py|rb|go|rs|java|kts?|swift|dart|php|cs|c|cc|cpp|h|hpp|sql|sh|rules)$"]
NOT_CODE = [r"(^|/)(node_modules|\.next|dist|build|coverage|docs|\.harness|\.claude|\.agents|\.gstack)/",
            r"\.wireflow\.html$", r"^design/"]

TOOL = stage.CMD_START + r"[\"']?(?:[^\s\"';&|]*/)?"
AUTOPLAN = re.compile(TOOL + r"gstack-autoplan\b")
APPROVED = re.compile(r"GSTACK_RESULT: skill=autoplan status=complete\b")
LOG = re.compile(TOOL + r"gstack-review-log\b")
GH_API = re.compile(stage.CMD_START + r"gh\s+api\b([^\n|;&]*)")
PULLS = re.compile(r"^/?repos/([^/]+/[^/]+)/pulls/?$")
FIELDS = ("-f", "-F", "--field", "--raw-field")

MESSAGES = {
    "ko": {
        "head": "🛑 gstack 관문 (lofo-dev-harness, {branch}): ",
        "default_branch": "`{branch}`에서 코드(`{path}`)를 바로 고칠 수 없습니다. 작업 브랜치를 먼저 만드세요 (feat/… · design/… · fix/… · chore/…).",
        "unknown": "브랜치 이름으로 작업 종류를 알 수 없습니다. 먼저 정하세요: `{stage} start --type feat|design|fix|chore`.",
        "record": "검토 기록은 직접 고치지 않습니다. 검토를 끝까지 돌리면 훅이 적습니다.",
        "autoplan": "이 작업에서 `/autoplan`을 끝낸 기록이 없습니다. 코드를 쓰기 전에 계획에 `/autoplan`을 돌리고 사용자 승인까지 받으세요. 기록은 훅이 남깁니다. ",
        "review": "`/review`를 끝낸 기록이 없습니다. PR을 올리기 전에 `/review`를 끝까지 돌리세요. 기록은 훅이 남깁니다. ",
        "stale": "`/review`를 돌린 뒤에 코드가 바뀌었습니다. 지금 코드로 `/review`를 다시 돌리세요. ",
        "skip": "사용자가 건너뛰라고 한 때만 `{cmd} skip {name} --reason \"<이유>\" --quote \"<사용자가 한 말>\"`을 씁니다. 사용자의 말을 지어내지 마세요.",
        "checkout": "`{head}` 브랜치가 열려 있는 폴더가 없어 확인할 수 없습니다. `git switch {head}` 뒤에 다시 하세요.",
    },
    "en": {
        "head": "🛑 gstack gate (lofo-dev-harness, {branch}): ",
        "default_branch": "code (`{path}`) cannot be edited directly on `{branch}`. Create a work branch first (feat/… · design/… · fix/… · chore/…).",
        "unknown": "the branch name does not say what kind of work this is. Say it first: `{stage} start --type feat|design|fix|chore`.",
        "record": "the review record is not edited by hand. The hook writes it when a review runs to its end.",
        "autoplan": "there is no record of a finished `/autoplan` for this work. Run `/autoplan` on the plan and get the user's approval before writing code. The hook records it. ",
        "review": "there is no record of a finished `/review`. Run `/review` to its end before opening a PR. The hook records it. ",
        "stale": "the code changed after the last `/review`. Run `/review` again on the current code. ",
        "skip": "Only when the user said to skip it: `{cmd} skip {name} --reason \"<why>\" --quote \"<the user's words>\"`. Never make up the user's words.",
        "checkout": "`{head}` is not checked out anywhere, so it cannot be checked. Run `git switch {head}`, then try again.",
    },
}


def is_code(path):
    return stage.matches(CODE, path) and not stage.matches(NOT_CODE, path)


class Gate:
    """What gstack has reviewed on the branch checked out at `root`."""

    def __init__(self, root):
        self.work = stage.Work(root)
        self.on = self.work.workflow.get("gstackGate") is True
        self.msg = MESSAGES.get(self.work.cfg.get("language"), MESSAGES["en"])
        self.store_path = stage.common_dir(root) / "lofo-dev-harness" / "gstack.json"

    # the store in the git directory: {"pending": {...}, "reviews": {branch: {...}}}
    def store(self):
        try:
            data = json.loads(self.store_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        return data if isinstance(data, dict) else {}

    def save_store(self, data):
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        temp = self.store_path.with_suffix(".{}.tmp".format(os.getpid()))
        temp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temp.replace(self.store_path)

    def code(self):
        return [p for p in self.work.changed() if is_code(p)]

    def fingerprint(self):
        return self.work.fingerprint(self.code())

    # recording
    def set_autoplan(self, **entry):
        self.work.record["autoplan"] = dict(date=stage.today(), **entry)
        self.work.save(dict(event="autoplan", **entry))

    def set_review(self, **entry):
        data = self.store()
        data.setdefault("reviews", {})[self.work.branch] = dict(date=stage.today(), code=self.fingerprint(), **entry)
        self.save_store(data)

    def finished(self, name):
        home = not self.work.branch or self.work.on_default
        if name == "review":
            if not home:
                self.set_review(status="done")
        elif home:  # planned before the work branch was made
            data = self.store()
            data["pending"] = {"at": int(time.time())}
            self.save_store(data)
        else:
            self.set_autoplan(status="done")

    def adopt(self):
        """Take over an /autoplan that ran before this branch had any commit. It counts for one branch."""
        data = self.store()
        pending = data.get("pending")
        if not pending:
            return False
        times = (stage.git(self.work.root, "log", "--format=%ct", "{}..HEAD".format(self.work.base)) or "").split()
        if times and int(times[-1]) < pending["at"]:
            return False
        del data["pending"]
        self.save_store(data)
        self.set_autoplan(status="done")
        return True

    # checking
    def missing_autoplan(self):
        return self.work.type in stage.STAGES and not self.work.record.get("autoplan") and not self.adopt()

    def problem(self):
        """The message key and review name that keep this branch from opening a PR, or None."""
        if not self.work.branch or self.work.on_default or not self.code():
            return None
        if self.work.type is None:
            return "unknown", None
        if self.missing_autoplan():
            return "autoplan", "autoplan"
        entry = (self.store().get("reviews") or {}).get(self.work.branch)
        if not entry:
            return "review", "review"
        return None if entry.get("code") == self.fingerprint() else ("stale", "review")

    def text(self, key, name=None, **fields):
        text = self.msg[key] + (self.msg["skip"] if name else "")
        fields.update(branch=self.work.branch, name=name or "", cmd=command("gstack_gate.py"), stage=command("stage.py"))
        for field, value in fields.items():
            text = text.replace("{" + field + "}", value)
        return text

    def deny(self, key, name=None, **fields):
        reason = self.msg["head"].replace("{branch}", self.work.branch) + self.text(key, name, **fields)
        stage.respond("PreToolUse", permissionDecision="deny", permissionDecisionReason=reason)


def command(script):
    return 'python3 "{}"'.format(Path(__file__).resolve().parent / script)


def gate_at(path):
    root = stage.toplevel(path)
    gate = Gate(root) if root else None
    return gate if gate and gate.on else None


# ----------------------------------------------------------------------- hook

def folder(payload, text=""):
    cwd = Path(payload.get("cwd") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd())
    moved = stage.LEADING_CD.match(text)
    return cwd / os.path.expanduser(moved.group(1).strip("\"'")) if moved else cwd


def runnable(command_text):
    return stage.HEREDOC.sub("<<heredoc", command_text.replace("\\\n", " "))


def finished_reviews(command_text, output):
    """Names of the gstack reviews that this successful command closed."""
    found = set()
    text = runnable(command_text)
    if AUTOPLAN.search(text) and APPROVED.search(output):
        found.add("autoplan")
    if LOG.search(text):
        for row in command_text.split("gstack-review-log")[1:]:
            skill = re.search(r'"skill"\s*:\s*"([\w-]+)"', row)
            if not skill:
                continue
            if skill.group(1) == "review" and not re.search(r'"completed"\s*:\s*false', row):
                found.add("review")
            if skill.group(1) == "plan-eng-review" and re.search(r'"via"\s*:\s*"autoplan"', row):
                found.add("autoplan")
    return found


def record(payload, command_text):
    if "gstack-" not in command_text:
        return
    response = payload.get("tool_response")
    output = response.get("stdout") if isinstance(response, dict) else response
    names = finished_reviews(command_text, output if isinstance(output, str) else "")
    gate = gate_at(folder(payload, command_text)) if names else None
    if gate:
        for name in sorted(names):
            gate.finished(name)


def check_edit(payload, file_path):
    target = (folder(payload) / file_path).resolve()
    gate = gate_at(target.parent)
    if not gate or not gate.work.branch:  # no branch: a rebase or a detached checkout
        return
    rel = target.relative_to(gate.work.root).as_posix()
    if rel.startswith(stage.WORK_DIR + "/"):
        return gate.deny("record")
    if not is_code(rel):
        return
    if gate.work.on_default:
        return gate.deny("default_branch", path=rel)
    if gate.work.type is None:
        return gate.deny("unknown")
    if gate.missing_autoplan():
        gate.deny("autoplan", "autoplan")


def api_fields(tokens):
    fields = {}
    for i, token in enumerate(tokens):
        value = None
        if token in FIELDS and i + 1 < len(tokens):
            value = tokens[i + 1]
        elif token.startswith(("--field=", "--raw-field=")):
            value = token.split("=", 1)[1]
        if value and "=" in value:
            key, _, fields[key] = value.partition("=")
    return fields


def new_prs(text):
    """(repository, head branch) of every PR this command opens or takes out of draft; None when not said."""
    for match in stage.PR.finditer(text):
        action, tokens = match.group(1), stage.split(match.group(2))
        if action == "merge" or {"--help", "-h", "--undo"} & set(tokens):
            continue
        repo = stage.option(tokens, "--repo", "-R")
        if action == "create":
            if not {"--draft", "-d"} & set(tokens):
                yield repo, stage.option(tokens, "--head", "-H")
        else:
            yield repo, ("pr", stage.pr_target(tokens))
    for match in GH_API.finditer(text):
        tokens = stage.split(match.group(1))
        repo = next((m.group(1) for m in map(PULLS.match, tokens) if m), None)
        fields = api_fields(tokens)
        method = stage.option(tokens, "-X", "--method")
        if repo and (method or ("POST" if fields or stage.option(tokens, "--input") else "GET")).upper() == "POST" \
                and fields.get("draft") != "true":
            yield repo, fields.get("head")


def check_pr(cwd, repo, head):
    gate = gate_at(cwd)
    if not gate:
        return False
    root = gate.work.root
    if repo and "{" not in repo and repo.lower() not in (stage.git(root, "remote", "-v") or "").lower():
        return False  # another repository
    if isinstance(head, tuple):
        info = stage.pr_info(root, head[1]) if head[1] else None
        head = info["headRefName"] if info else None  # GitHub did not answer: check this branch
    head = (head or gate.work.branch).split(":")[-1]
    if head != gate.work.branch:
        place = stage.checkout_of(root, head)
        if not place:
            gate.deny("checkout", head=head)
            return True
        gate = Gate(place)
    why = gate.problem()
    if why:
        gate.deny(*why)
    return bool(why)


def run_hook():
    payload = json.load(sys.stdin)
    tool_input = payload["tool_input"]
    text = tool_input.get("command")
    if payload.get("hook_event_name") == "PostToolUse":
        if isinstance(text, str):
            record(payload, text)
    elif isinstance(tool_input.get("file_path"), str):
        check_edit(payload, tool_input["file_path"])
    elif isinstance(text, str):
        text = runnable(text)
        for repo, head in new_prs(text):
            if check_pr(folder(payload, text), repo, head):
                return
    elif str(payload.get("tool_name", "")).endswith("create_pull_request") and not tool_input.get("draft"):
        repo = "{}/{}".format(tool_input["owner"], tool_input["repo"]) if tool_input.get("owner") else None
        check_pr(folder(payload), repo, tool_input.get("head"))


# ------------------------------------------------------------------- commands

def print_status(gate):
    print("branch:   {} ({})".format(gate.work.branch, gate.work.type or "type unknown: run stage.py start --type"))
    if not gate.on:
        print("gate:     off (workflow.gstackGate)")
    plan = gate.work.record.get("autoplan") or {}
    needed = gate.work.type in stage.STAGES
    waiting = " (one that ran before this branch is waiting to be used)" if gate.store().get("pending") else ""
    print("autoplan: {}".format(plan.get("status") or ("none" + waiting if needed else "not needed")))
    entry = (gate.store().get("reviews") or {}).get(gate.work.branch) or {}
    state = "none" if not entry else entry["status"] if entry.get("code") == gate.fingerprint() else "stale"
    print("review:   {} ({} code files changed)".format(state, len(gate.code())))


def main(argv=None):
    parser = argparse.ArgumentParser(description="gstack gate: /autoplan before code, /review before a PR.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("hook")
    sub.add_parser("status")
    p = sub.add_parser("skip")
    p.add_argument("name", choices=REVIEWS)
    p.add_argument("--reason")
    p.add_argument("--quote")
    options = parser.parse_args(argv)
    if options.command == "hook":
        try:
            run_hook()
        except Exception:  # a broken hook must not stop the work
            pass
        return 0
    try:
        root = stage.toplevel(Path.cwd())
        if not root:
            raise stage.StageError("not inside a git repository")
        gate = Gate(root)
        if not gate.work.branch or gate.work.on_default:
            raise stage.StageError("switch to a work branch first")
        if options.command == "skip":
            entry = dict(status="skipped", reason=stage.need(options.reason, "--reason", "why it is skipped"),
                         quote=stage.need(options.quote, "--quote", "the user's own words allowing it"))
            gate.set_autoplan(**entry) if options.name == "autoplan" else gate.set_review(**entry)
        print_status(gate)
    except stage.StageError as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
