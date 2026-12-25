#!/usr/bin/env python3
"""Stage gate: keep `feat` and `design` work in order (design before screen code, compared before release).

One record per work branch, committed with it: .harness/work/<branch, "/" as "-">.json

Commands (run inside the repository, on the work branch):
  status                                          what is settled and what is missing
  start --type feat|design|fix|chore              say what kind of work this is, when the branch name does not
  pass plan|flow|design --evidence E [--quote Q]  a stage is approved (design needs the user's words)
  na plan|flow --reason R                         this work does not need the stage
  skip plan|flow|design|compare --reason R --quote Q   the user allowed skipping it
  reopen plan|flow|design --reason R              a change request: this stage and the later ones open again
  compare --evidence E (--design-updated D | --left L ...)   the built screens next to the design
  security --review FILE                          the security review that ended in GO

Hook (PreToolUse on Edit|Write|MultiEdit and Bash, and UserPromptSubmit):
  hook [--required] [--lang ko|en]

  Blocks, for feat and design work only:
  - editing screen code before the design is settled
  - `gh pr create` (not --draft) and `gh pr ready` without a comparison of the current screen code
  - `gh pr merge` and production deploys with differences left or a needed security GO missing
  On with "workflow": {"stageGate": true} in .harness/config.json, or with --required (a repository
  can copy this one file and turn it on in its own .claude/settings.json).

Limits: the record is written by the agent, so the gate proves that a record exists, not that it is
true. Edits by Codex, people or shell commands are not seen when they happen, only at the PR.
Standard library only, Python 3.8+. A copy without security.py next to it skips the security check.
"""
from __future__ import annotations

import argparse
import datetime
import hashlib
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

WORK_DIR = ".harness/work"
STAGES = {"feat": ("plan", "flow", "design"), "design": ("flow", "design")}
TYPES = ("feat", "design", "fix", "chore")
PREFIXES = {
    "feat": "feat", "feature": "feat", "design": "design",
    "fix": "fix", "bugfix": "fix", "hotfix": "fix",
    "chore": "chore", "docs": "chore", "refactor": "chore", "test": "chore", "perf": "chore", "ci": "chore",
    "build": "chore", "revert": "chore", "release": "chore", "dependabot": "chore", "renovate": "chore",
}
DEFAULT_SCREENS = [r"\.(tsx|jsx|vue|svelte|astro|css|scss|sass|less|html)$"]
NOT_SCREENS = [
    r"(^|/)(node_modules|\.next|dist|build|coverage|docs|\.harness|\.claude|\.agents|tests?|__tests__|e2e|spec|fixtures|api)/",
    r"\.(test|spec|stories)\.[a-z]+$",
    r"\.wireflow\.html$",
    r"^design/",
]
EMPTY_TREE = "4b825dc642cb6eb9a060e54bf8d69288fbee4904"

# Only text that runs as a command counts (same rules as the other hooks).
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
CMD_START = r"(?:^|[;&|(\n]|\$\()\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*"
RUNNER = CMD_START + r"(?:(?:npx|bunx|pnpm\s+dlx|pnpm\s+exec|yarn\s+dlx)\s+)?"
PR = re.compile(CMD_START + r"gh\s+pr\s+(create|ready|merge)\b([^\n|;&]*)")
DEPLOYS = [
    re.compile(RUNNER + r"vercel\b[^\n|;&]*\s(?:--prod\b|--target[= ]production\b|promote\b)"),
    re.compile(CMD_START + r"gcloud\b[^\n|;&]*\sdeploy\b"),
]
FIREBASE = re.compile(RUNNER + r"firebase(?:-tools)?\b[^\n|;&]*\sdeploy\b([^\n|;&]*)")
LEADING_CD = re.compile(r"^\s*cd\s+(\"[^\"]+\"|'[^']+'|[^\s;&|]+)\s*(?:&&|;|\n)")
LOOK_WORDS = re.compile(
    r"디자인|화면|시안|버튼|색|간격|여백|글꼴|글씨|배치|모달|팝업|레이아웃|아이콘|입력\s*칸|"
    r"\b(?:design|screens?|buttons?|colou?rs?|spacing|layout|fonts?|modal|dialog|icons?|UI)\b", re.I)

MESSAGES = {
    "ko": {
        "head": "🛑 단계 관문 (lofo-dev-harness, {branch}): ",
        "default_branch": "`{branch}`에서 화면 코드를 바로 고칠 수 없습니다. 작업 브랜치를 먼저 만드세요 (feat/… · design/… · fix/…).",
        "unknown": "브랜치 이름으로 작업 종류를 알 수 없습니다. 먼저 정하세요: `{cmd} start --type feat|design|fix|chore`.",
        "code": "디자인을 확정하기 전에는 화면 코드(`{path}`)를 고칠 수 없습니다. 남은 단계: {missing}. "
                "시안을 만들어 사용자에게 보여 주고, 확정을 받으면 `{cmd} pass design --evidence <시안 링크> --quote \"<사용자가 한 말>\"`로 적으세요. "
                "사용자가 건너뛰라고 한 때만 `skip`을 씁니다. 사용자의 말을 지어내지 마세요.",
        "record": "단계 기록은 직접 고치지 않습니다. `{cmd}` 명령을 쓰세요.",
        "pr_design": "화면 코드가 바뀌었는데 확정하지 않은 단계가 있습니다: {missing}. `{cmd} status`로 확인하세요.",
        "compare_missing": "구현한 화면을 시안과 맞대어 본 기록이 없습니다. 화면을 띄워 시안과 비교한 뒤 `{cmd} compare`로 적으세요.",
        "compare_stale": "시안과 비교한 뒤에 화면 코드가 바뀌었습니다. 다시 비교하고 `{cmd} compare`로 적으세요.",
        "left": "시안과 다른 곳이 남아 있습니다: {left}. 맞춘 뒤 다시 비교하세요.",
        "security": "보안 관문 대상 변경({cats})인데 지금 코드에 대한 GO 기록이 없습니다. "
                    "/lofo-dev-harness:security-gate에서 GO를 받은 뒤 `{cmd} security --review <검토 결과 파일>`로 적으세요.",
        "checkout": "이 브랜치가 열려 있는 폴더가 없어 확인할 수 없습니다. `git switch {branch}` 뒤에 다시 병합하세요.",
        "lookup": "어떤 브랜치를 병합하는지 GitHub에서 확인하지 못했습니다. 그 브랜치로 옮긴 뒤 다시 실행하세요.",
        "sync": "로컬 브랜치와 PR의 마지막 커밋이 다릅니다. 푸시하거나 받아 온 뒤 다시 확인하세요.",
        "dirty": "커밋하지 않은 화면 코드나 단계 기록이 있습니다: {files}. 커밋하고 푸시한 뒤 병합하세요.",
        "prompt": "📐 단계 관문 ({branch}): 디자인이 확정된 상태입니다. 이번 요청이 화면의 모양·배치·입력 칸을 바꾸는 것이면 코드보다 시안이 먼저입니다. "
                  "`{cmd} reopen design --reason \"<요청>\"`으로 다시 열고(화면 구조나 이동이 바뀌면 `reopen flow`), 시안 수정 → 사용자 확정 → 코드 순서로 하세요. "
                  "모양이 바뀌지 않는 요청이면 그대로 진행합니다.",
        "stages": {"plan": "기획", "flow": "화면 설계", "design": "디자인"},
    },
    "en": {
        "head": "🛑 Stage gate (lofo-dev-harness, {branch}): ",
        "default_branch": "screen code cannot be edited directly on `{branch}`. Create a work branch first (feat/… · design/… · fix/…).",
        "unknown": "the branch name does not say what kind of work this is. Say it first: `{cmd} start --type feat|design|fix|chore`.",
        "code": "screen code (`{path}`) cannot change before the design is approved. Open stages: {missing}. "
                "Show the user the design and, once they approve it, record it: `{cmd} pass design --evidence <design link> --quote \"<the user's words>\"`. "
                "Use `skip` only when the user said to skip. Never make up the user's words.",
        "record": "the stage record is not edited by hand. Use the `{cmd}` commands.",
        "pr_design": "screen code changed while stages are still open: {missing}. See `{cmd} status`.",
        "compare_missing": "there is no record of comparing the built screens with the design. Open the screens next to the design, then record it with `{cmd} compare`.",
        "compare_stale": "screen code changed after the last comparison with the design. Compare again and record it with `{cmd} compare`.",
        "left": "differences from the design are left: {left}. Fix them and compare again.",
        "security": "this change needs the security gate ({cats}) and there is no GO for the current code. "
                    "Get GO from /lofo-dev-harness:security-gate, then record it: `{cmd} security --review <review result file>`.",
        "checkout": "this branch is not checked out anywhere, so it cannot be checked. Run `git switch {branch}`, then merge again.",
        "lookup": "GitHub did not say which branch this merges. Switch to that branch and run it again.",
        "sync": "the local branch and the PR are at different commits. Push or pull, then check again.",
        "dirty": "screen code or the stage record is not committed: {files}. Commit and push before merging.",
        "prompt": "📐 Stage gate ({branch}): the design is approved. If this request changes how a screen looks, its layout or its fields, the design changes before the code. "
                  "Open it again with `{cmd} reopen design --reason \"<request>\"` (`reopen flow` when the structure or navigation changes), then design → the user's approval → code. "
                  "If the look does not change, carry on.",
        "stages": {"plan": "planning", "flow": "screen design", "design": "visual design"},
    },
}


class StageError(Exception):
    pass


def matches(patterns, path):
    for pattern in patterns:
        try:
            if re.search(pattern, path):
                return True
        except (re.error, TypeError):
            continue
    return False


def git(root, *args, stdin=None):
    """Output of a git command, or None when it fails."""
    proc = subprocess.run(["git", *args], cwd=str(root), capture_output=True, text=True, input=stdin)
    return proc.stdout if proc.returncode == 0 else None


def toplevel(path):
    path = Path(path)
    while not path.is_dir():
        if path == path.parent:
            return None
        path = path.parent
    out = git(path, "rev-parse", "--show-toplevel")
    return Path(out.strip()).resolve() if out else None


def common_dir(root):
    out = git(root, "rev-parse", "--git-common-dir")
    return (Path(root) / out.strip()).resolve() if out else None


class Work:
    """The work branch checked out at `root`, its record and its changed screen files."""

    def __init__(self, root):
        self.root = Path(root)
        try:
            cfg = json.loads((self.root / ".harness" / "config.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cfg = {}
        self.cfg = cfg if isinstance(cfg, dict) else {}
        workflow = self.cfg.get("workflow")
        self.workflow = workflow if isinstance(workflow, dict) else {}
        self.branch = (git(self.root, "branch", "--show-current") or "").strip()
        self.rel = "{}/{}.json".format(WORK_DIR, re.sub(r"[^\w.-]+", "-", self.branch))
        self.record = self._load()

    def _load(self):
        try:
            data = json.loads((self.root / self.rel).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        # Another branch whose name maps to the same file must not lend its approvals.
        if not isinstance(data, dict) or data.get("branch") != self.branch:
            data = {}
        return data

    def save(self, event):
        rec = self.record
        rec.update(version=1, branch=self.branch, type=self.type)
        rec.setdefault("history", []).append(dict(date=today(), **event))
        path = self.root / self.rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    @property
    def base(self):
        ref = (git(self.root, "symbolic-ref", "--quiet", "--short", "refs/remotes/origin/HEAD") or "").strip()
        if ref:
            return ref
        for name in ("origin/main", "origin/master", "main", "master"):
            if git(self.root, "rev-parse", "--verify", "--quiet", name):
                return name
        return None

    @property
    def on_default(self):
        base = self.base
        return self.branch in ("main", "master") or (base or "").split("/", 1)[-1] == self.branch

    @property
    def type(self):
        named = branch_type(self.branch)
        said = self.record.get("type")
        # A record may name an unnamed branch or make the rules stricter, never looser.
        if named in STAGES or said not in TYPES:
            return named
        return said if named is None or said in STAGES else named

    def stage(self, name):
        entry = self.record.get("stages", {}).get(name)
        return entry if isinstance(entry, dict) else {}

    def open_stages(self, before=None):
        names = STAGES.get(self.type, ())
        if before:
            names = names[:names.index(before)]
        return [n for n in names if self.stage(n).get("status") not in ("passed", "na", "skipped")]

    def is_screen(self, rel):
        return matches(self.workflow.get("screenCode") or DEFAULT_SCREENS, rel) and not matches(NOT_SCREENS, rel)

    def changed(self):
        base = self.base
        start = (git(self.root, "merge-base", base, "HEAD") or "").strip() if base else ""
        diff = git(self.root, "diff", "--name-only", "--no-renames", "-z", start or EMPTY_TREE)
        new = git(self.root, "ls-files", "--others", "--exclude-standard", "-z")
        if diff is None or new is None:
            raise StageError("cannot list the changed files")
        return sorted({p for p in (diff + new).split("\0") if p})

    def screens(self):
        return [p for p in self.changed() if self.is_screen(p)]

    def fingerprint(self, files):
        """Content hash of the files as they are on disk; committing them does not change it."""
        present = [p for p in files if (self.root / p).is_file()]
        hashes = (git(self.root, "hash-object", "--stdin-paths", stdin="\n".join(present) + "\n") or "").split() if present else []
        if len(hashes) != len(present):
            raise StageError("cannot hash the changed files")
        by_path = dict(zip(present, hashes))
        text = "\n".join("{} {}".format(by_path.get(p, "deleted"), p) for p in files)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()[:16]

    def security_scope(self):
        """(categories, files) that need the security gate, or None when security.py is not here."""
        if not (Path(__file__).resolve().parent / "security.py").is_file():
            return None
        security = load_security()
        cfg = security.load_config(self.root)
        found = security.scope(self.root, self.base, cfg)
        skip = (cfg["reviewsDir"].rstrip("/") + "/", ".harness/")
        cats, files = set(), set()
        for cat in found["gateCategories"]:
            hits = [p for p in found["categories"][cat] if not p.startswith(skip) and p != cfg["decisions"]]
            if hits:
                cats.add(cat)
                files.update(hits)
        return sorted(cats), sorted(files)


def load_security():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    sys.dont_write_bytecode = True
    import security
    return security


def branch_type(branch):
    return PREFIXES.get(branch.split("/", 1)[0].lower()) if "/" in branch else None


def today():
    return datetime.date.today().isoformat()


# --------------------------------------------------------------------- checks

def command_name():
    return 'python3 "{}"'.format(Path(__file__).resolve())


def problem(work, level, msg):
    """Why this branch may not open a PR (level "pr") or be merged or deployed ("release"), or None."""
    if not work.branch or work.on_default or work.type in ("fix", "chore"):
        return None
    screens = work.screens()
    if work.type is None:
        return msg["unknown"] if screens else None
    if screens:
        missing = work.open_stages()
        if missing:
            return msg["pr_design"].replace("{missing}", names(missing, msg))
        compare = work.record.get("compare") or {}
        # Skipping the design with the user's OK leaves nothing to compare with yet.
        if compare or work.stage("design").get("status") != "skipped":
            if not compare:
                return msg["compare_missing"]
            if compare.get("code") != work.fingerprint(screens):
                return msg["compare_stale"]
            if level == "release" and compare.get("left"):
                return msg["left"].replace("{left}", " / ".join(compare["left"]))
    if level == "release":
        scope = work.security_scope()
        if scope and scope[0]:
            review = work.record.get("security") or {}
            if review.get("code") != work.fingerprint(scope[1]):
                return msg["security"].replace("{cats}", ", ".join(scope[0]))
    return None


def names(stages, msg):
    return ", ".join(msg["stages"][s] for s in stages)


# ----------------------------------------------------------------------- hook

def enabled(work, required, project):
    if work.workflow.get("stageGate") is True:
        return True
    # --required covers the project itself and its worktrees, not other repositories.
    return required and bool(project) and common_dir(work.root) == common_dir(project)


def respond(event, **fields):
    print(json.dumps({"hookSpecificOutput": dict(hookEventName=event, **fields)}, ensure_ascii=False))


def deny(work, msg, text, **fields):
    text = msg["head"] + text
    for key, value in dict(branch=work.branch, cmd=command_name(), **fields).items():
        text = text.replace("{" + key + "}", value)
    respond("PreToolUse", permissionDecision="deny", permissionDecisionReason=text)


def split(text):
    try:
        return shlex.split(text)
    except ValueError:
        return text.split()


def option(tokens, *flags):
    for i, token in enumerate(tokens):
        if token in flags and i + 1 < len(tokens):
            return tokens[i + 1]
        for flag in flags:
            if flag.startswith("--") and token.startswith(flag + "="):
                return token.split("=", 1)[1]
    return None


def pr_target(tokens):
    """The PR number, URL or branch given to `gh pr merge|ready`, if any."""
    takes_value = {"-b", "--body", "-F", "--body-file", "-t", "--subject", "-A", "--author-email",
                   "--match-head-commit", "-R", "--repo"}
    skip = False
    for token in tokens:
        if skip:
            skip = False
        elif token in takes_value:
            skip = True
        elif not token.startswith("-"):
            return token
    return None


def pr_info(root, target):
    try:
        proc = subprocess.run(["gh", "pr", "view", *([target] if target else []), "--json", "headRefName,headRefOid,files"],
                              cwd=str(root), capture_output=True, text=True, timeout=8)
        data = json.loads(proc.stdout) if proc.returncode == 0 else None
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None
    return data if isinstance(data, dict) and data.get("headRefName") else None


def checkout_of(root, branch):
    """The folder (main checkout or worktree) that has the branch checked out."""
    path = None
    for line in (git(root, "worktree", "list", "--porcelain") or "").splitlines():
        if line.startswith("worktree "):
            path = line[len("worktree "):]
        elif line == "branch refs/heads/" + branch:
            return path
    return None


def check_edit(payload, tool_input, project, options):
    file_path = tool_input.get("file_path")
    if not isinstance(file_path, str) or not file_path:
        return
    target = Path(file_path)
    if not target.is_absolute():
        target = Path(payload.get("cwd") or project) / target
    target = target.resolve()
    root = toplevel(target.parent)
    if not root:
        return
    work = Work(root)
    if not work.branch or not enabled(work, options.required, project):  # no branch: a rebase or a detached checkout
        return
    msg = messages(work, options.lang)
    rel = target.relative_to(root).as_posix()
    if rel.startswith(WORK_DIR + "/"):
        return deny(work, msg, msg["record"])
    if not work.is_screen(rel):
        return
    if work.on_default:
        return deny(work, msg, msg["default_branch"])
    if work.type is None:
        return deny(work, msg, msg["unknown"])
    missing = work.open_stages()
    if missing:
        deny(work, msg, msg["code"], path=rel, missing=names(missing, msg))


def check_command(payload, tool_input, project, options):
    command = tool_input.get("command")
    if not isinstance(command, str):
        return
    text = HEREDOC.sub("<<heredoc", command)
    prs = list(PR.finditer(text))
    deploy = any(p.search(text) for p in DEPLOYS)
    for match in FIREBASE.finditer(text):
        only = option(split(match.group(1)), "--only")
        deploy = deploy or only is None or "hosting" in only  # rules and indexes go out before the code
    if not prs and not deploy:
        return
    cwd = Path(payload.get("cwd") or project)
    moved = LEADING_CD.match(text)
    if moved:
        cwd = cwd / os.path.expanduser(moved.group(1).strip("\"'"))
    root = toplevel(cwd)
    if not root:
        return
    work = Work(root)
    if not enabled(work, options.required, project):
        return
    msg = messages(work, options.lang)

    for match in prs:
        action, tokens = match.group(1), split(match.group(2))
        if "--help" in tokens or "-h" in tokens:
            continue
        repo = option(tokens, "--repo", "-R")
        if repo and repo.lower() not in (git(root, "remote", "-v") or "").lower():
            continue  # another repository
        if action == "ready" and "--undo" in tokens or action == "merge" and "--disable-auto" in tokens:
            continue
        subject, info = work, None
        if action == "create":
            if "--draft" in tokens or "-d" in tokens:
                continue
            head = (option(tokens, "--head", "-H") or work.branch).split(":")[-1]
        else:
            target = pr_target(tokens)
            info = pr_info(root, target)
            if not info and target:
                return deny(work, msg, msg["lookup"])
            head = info["headRefName"] if info else work.branch
        if head != work.branch:
            if branch_type(head) in ("fix", "chore"):
                continue
            place = checkout_of(root, head)
            if not place:
                files = [f.get("path", "") for f in (info or {}).get("files") or []]
                if info and branch_type(head) is None and not any(work.is_screen(f) for f in files):
                    continue
                return deny(work, msg, msg["checkout"].replace("{branch}", head))
            subject = Work(place)
        why = problem(subject, "release" if action == "merge" else "pr", msg)
        if not why and action == "merge" and subject.type in STAGES:
            why = unsynced(subject, info, msg)
        if why:
            return deny(subject, msg, why)
    if deploy:
        why = problem(work, "release", msg)
        if why:
            deny(work, msg, why)


def unsynced(work, info, msg):
    """What was checked is the folder on disk; make sure that is also what gets merged."""
    if info and info.get("headRefOid") and info["headRefOid"] != (git(work.root, "rev-parse", "HEAD") or "").strip():
        return msg["sync"]
    paths = work.screens() + ([work.rel] if (work.root / work.rel).is_file() else [])
    out = git(work.root, "status", "--porcelain", "-z", "--untracked-files=all", "--", *paths) if paths else ""
    dirty = [entry[3:] for entry in (out or "").split("\0") if entry]
    return msg["dirty"].replace("{files}", ", ".join(dirty[:5])) if dirty else None


def check_prompt(payload, project, options):
    prompt = payload.get("prompt")
    if not isinstance(prompt, str) or not LOOK_WORDS.search(prompt):
        return
    root = toplevel(payload.get("cwd") or project)
    if not root:
        return
    work = Work(root)
    if work.type not in STAGES or work.stage("design").get("status") != "passed" or not enabled(work, options.required, project):
        return
    msg = messages(work, options.lang)
    respond("UserPromptSubmit", additionalContext=msg["prompt"].format(branch=work.branch, cmd=command_name()))


def messages(work, lang):
    return MESSAGES.get(work.cfg.get("language") or lang, MESSAGES["en"])


def run_hook(options):
    payload = json.load(sys.stdin)
    if not isinstance(payload, dict):
        return
    project = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    if payload.get("hook_event_name") == "UserPromptSubmit":
        return check_prompt(payload, project, options)
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return
    if "file_path" in tool_input:
        check_edit(payload, tool_input, project, options)
    else:
        check_command(payload, tool_input, project, options)


# ------------------------------------------------------------------- commands

def need(value, flag, why):
    if not (value or "").strip():
        raise StageError("{} is required: {}".format(flag, why))
    return value.strip()


def settle(work, name, status, **fields):
    if name not in STAGES[work.type]:
        raise StageError("{} work has no {} stage".format(work.type, name))
    before = work.open_stages(before=name)
    if before:
        raise StageError("settle the earlier stages first: " + ", ".join(before))
    fields = {k: v for k, v in fields.items() if v}
    work.record.setdefault("stages", {})[name] = dict(status=status, date=today(), **fields)
    work.save(dict(event=status, stage=name, **fields))


def print_status(work):
    print("branch:   {} ({})".format(work.branch, work.type or "type unknown: run start --type"))
    if work.type not in STAGES:
        return
    for name in STAGES[work.type]:
        entry = work.stage(name)
        note = entry.get("evidence") or entry.get("reason") or ""
        print("{:<9} {} {}".format(name + ":", entry.get("status", "open"), note).rstrip())
    screens = work.screens()
    compare = work.record.get("compare") or {}
    state = "none" if not compare else "stale" if compare.get("code") != work.fingerprint(screens) else \
        "differences left" if compare.get("left") else "done"
    print("compare:  {} ({} screen files changed)".format(state, len(screens)))
    for level, label in (("pr", "open a PR"), ("release", "merge")):
        why = problem(work, level, MESSAGES["en"])
        print("{}: {}".format(label, "ready" if not why else "blocked - " + why.replace("{cmd}", "stage.py")))


def run_command(options):
    root = toplevel(Path.cwd())
    if not root:
        raise StageError("not inside a git repository")
    work = Work(root)
    if not work.branch or work.on_default:
        raise StageError("switch to a work branch first")
    name = options.command

    if name == "status":
        return print_status(work)
    if name == "start":
        named = branch_type(work.branch)
        if named in STAGES and options.type != named:
            raise StageError("the branch name says {}; rename the branch if that is wrong".format(named))
        work.record["type"] = options.type
        if work.type != options.type:
            raise StageError("the branch name says {}".format(named))
        work.save(dict(event="start"))
        return print_status(work)
    if work.type not in STAGES:
        raise StageError("only feat and design work has stages; use start --type first if this is one")

    if name == "pass":
        evidence = need(options.evidence, "--evidence", "a link or path to what was approved")
        if options.stage == "design":
            need(options.quote, "--quote", "the user's own words approving the design")
        settle(work, options.stage, "passed", evidence=evidence, quote=options.quote)
    elif name == "na":
        settle(work, options.stage, "na", reason=need(options.reason, "--reason", "why this work does not need it"))
    elif name == "skip":
        reason = need(options.reason, "--reason", "why it is skipped")
        quote = need(options.quote, "--quote", "the user's own words allowing it")
        if options.stage == "compare":
            if work.open_stages():
                raise StageError("settle first: " + ", ".join(work.open_stages()))
            work.record["compare"] = dict(status="skipped", date=today(), reason=reason, quote=quote,
                                          code=work.fingerprint(work.screens()))
            work.save(dict(event="skipped", stage="compare", reason=reason, quote=quote))
        else:
            settle(work, options.stage, "skipped", reason=reason, quote=quote)
        print("note: write what is left to align with the design in the PR body and the handoff")
    elif name == "reopen":
        stages = STAGES[work.type]
        if options.stage not in stages:
            raise StageError("{} work has no {} stage".format(work.type, options.stage))
        reason = need(options.reason, "--reason", "what the user asked to change")
        for later in stages[stages.index(options.stage):]:
            work.record.get("stages", {}).pop(later, None)
        work.record.pop("compare", None)
        work.save(dict(event="reopened", stage=options.stage, reason=reason))
    elif name == "compare":
        evidence = need(options.evidence, "--evidence", "screenshots, or where the comparison is written down")
        if work.open_stages():
            raise StageError("settle first: " + ", ".join(work.open_stages()))
        left = [item.strip() for item in options.left or [] if item.strip()]
        if not left:
            need(options.design_updated, "--design-updated",
                 "the main design screen that now matches the code (or list the differences with --left)")
        fields = {k: v for k, v in dict(evidence=evidence, designUpdated=options.design_updated, left=left).items() if v}
        work.record["compare"] = dict(status="done", date=today(), code=work.fingerprint(work.screens()), **fields)
        work.save(dict(event="compared", **fields))
    elif name == "security":
        path = Path(options.review).resolve()
        if root not in path.parents or not path.is_file():
            raise StageError("--review must be a file in this repository")
        scope = work.security_scope()
        if scope is None:
            raise StageError("security.py is not next to this file")
        if load_security().read_verdict(path.read_text(encoding="utf-8")) != "GO":
            raise StageError("the review does not end in GO")
        rel = path.relative_to(root).as_posix()
        work.record["security"] = dict(review=rel, date=today(), code=work.fingerprint(scope[1]))
        work.save(dict(event="security GO", review=rel))
    print_status(work)


def build_parser():
    parser = argparse.ArgumentParser(description="Stage gate for feat and design work.")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("status")
    sub.add_parser("start").add_argument("--type", choices=TYPES, required=True)
    stages = STAGES["feat"]
    p = sub.add_parser("pass")
    p.add_argument("stage", choices=stages)
    p.add_argument("--evidence")
    p.add_argument("--quote")
    p = sub.add_parser("na")
    p.add_argument("stage", choices=stages[:-1])
    p.add_argument("--reason")
    p = sub.add_parser("skip")
    p.add_argument("stage", choices=stages + ("compare",))
    p.add_argument("--reason")
    p.add_argument("--quote")
    p = sub.add_parser("reopen")
    p.add_argument("stage", choices=stages)
    p.add_argument("--reason")
    p = sub.add_parser("compare")
    p.add_argument("--evidence")
    p.add_argument("--design-updated")
    p.add_argument("--left", action="append")
    sub.add_parser("security").add_argument("--review", required=True)
    p = sub.add_parser("hook")
    p.add_argument("--required", action="store_true")
    p.add_argument("--lang", choices=("ko", "en"))
    return parser


def main(argv=None):
    options = build_parser().parse_args(argv)
    if options.command == "hook":
        try:
            run_hook(options)
        except Exception:  # a broken hook must not stop the work
            pass
        return 0
    try:
        run_command(options)
    except StageError as exc:
        print("error: {}".format(exc), file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
