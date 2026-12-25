#!/usr/bin/env python3
"""PreToolUse hook (Bash): remind before commit, push, PR, merge or deploy in lofo-dev-harness projects.

The harness rule: commit, push, PRs, merges and deploys happen only when the user asks
(collaborative mode, and autonomous mode until it ships). That rule sits in AGENTS.md, read
long before the command runs; this hook repeats it next to the command, at the moment it runs.

Before `gh pr create` it also names the PR body format for each type (templates/<lang>/pr.md).

Non-blocking on purpose: when the user did ask, the command goes ahead without an extra prompt.
Always exits 0 and stays silent without .harness/config.json.
"""
import json
import os
import re
import sys

# Only text that runs as a command counts: heredoc bodies are dropped, and the command must sit
# at the start or right after a shell separator, so a PR body or an issue comment that mentions
# the command does not trigger the hook.
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
CMD_START = r"(?:^|[;&|(\n]|\$\()\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*"


def runnable(command):
    return HEREDOC.sub("<<heredoc", command)
# git global options such as -C <dir> or -c key=value may come before the subcommand.
GIT = CMD_START + r"git\b(?:\s+-[Cc]\s+\S+|\s+--?[\w.-]+(?:=\S+)?)*\s+"
RUNNER = CMD_START + r"(?:(?:npx|bunx|pnpm\s+dlx|pnpm\s+exec|yarn\s+dlx)\s+)?"
ACTIONS = [
    ("commit", re.compile(GIT + r"commit\b")),
    ("push", re.compile(GIT + r"push\b")),
    ("pr", re.compile(CMD_START + r"gh\s+pr\s+(?:create|merge)\b")),
    ("deploy", re.compile(
        RUNNER + r"vercel\b[^\n|;&]*\s(?:--prod\b|deploy\b|promote\b)"
        r"|" + RUNNER + r"firebase(?:-tools)?\b[^\n|;&]*\sdeploy\b"
        r"|" + RUNNER + r"supabase\s+db\s+push\b"
        r"|" + CMD_START + r"gcloud\b[^\n|;&]*\sdeploy\b"
    )),
]
PR_CREATE = re.compile(CMD_START + r"gh\s+pr\s+create\b")
TEMPLATES = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")

MESSAGES = {
    "ko": {
        "names": {"commit": "커밋", "push": "푸시", "pr": "PR 만들기·병합", "deploy": "배포·호스팅 DB 변경"},
        "sep": ", ",
        "line": "🛑 lofo-dev-harness 협업 규칙: {actions}은(는) 사용자가 요청하거나 확인한 때만 합니다. "
                "사용자가 이번에 직접 요청했는지 확인하고, 요청이 없었다면 실행하지 말고 먼저 물어보세요.",
        "pr_body": " 📝 PR 본문은 항목 제목까지 한국어로, 종류별 틀로 씁니다. feat·chore: 왜 → 바뀐 것 → 확인, "
                   "design: 왜 → 바뀐 화면 → 시안 대조 → 확인, fix: 문제 → 고친 방법 → 확인. 확인에는 실제로 돌린 것만 적습니다. 틀: {path}",
    },
    "en": {
        "names": {"commit": "commit", "push": "push", "pr": "creating or merging a PR", "deploy": "deploys and hosted database changes"},
        "sep": ", ",
        "line": "🛑 lofo-dev-harness collaboration rule: {actions} only when the user asks or confirms. "
                "Check that the user asked for this; if not, do not run it and ask first.",
        "pr_body": " 📝 Write the PR body in the format for its type. feat and chore: Why → What changed → Verification; "
                   "design: Why → Changed screens → Design comparison → Verification; fix: Problem → Change → Verification. Verification lists only what was really run. Format: {path}",
    },
}


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict):
        return
    command = (payload.get("tool_input") or {}).get("command") if isinstance(payload.get("tool_input"), dict) else None
    if not isinstance(command, str) or not command:
        return

    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    try:
        with open(os.path.join(root, ".harness", "config.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except Exception:
        return
    if not isinstance(cfg, dict):
        return

    text = runnable(command)
    found = [name for name, pattern in ACTIONS if pattern.search(text)]
    if not found:
        return
    lang = "ko" if cfg.get("language") == "ko" else "en"
    msg = MESSAGES[lang]
    actions = msg["sep"].join(msg["names"][name] for name in found)
    context = msg["line"].format(actions=actions)
    if PR_CREATE.search(text):
        context += msg["pr_body"].format(path=os.path.join(TEMPLATES, lang, "pr.md"))
    print(
        json.dumps(
            {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": context}},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
