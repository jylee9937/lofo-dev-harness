#!/usr/bin/env python3
"""PreToolUse hook (Bash): remind before commit, push, PR, merge or deploy in lofo-dev-harness projects.

The harness rule: commit, push, PRs, merges and deploys happen only when the user asks
(collaborative mode, and autonomous mode until it ships). That rule sits in AGENTS.md, read
long before the command runs; this hook repeats it next to the command, at the moment it runs.

Non-blocking on purpose: when the user did ask, the command goes ahead without an extra prompt.
Always exits 0 and stays silent without .harness/config.json.
"""
import json
import os
import re
import sys

# git global options such as -C <dir> or -c key=value may come before the subcommand.
GIT = r"\bgit\b(?:\s+-[Cc]\s+\S+|\s+--?[\w.-]+(?:=\S+)?)*\s+"
ACTIONS = [
    ("commit", re.compile(GIT + r"commit\b")),
    ("push", re.compile(GIT + r"push\b")),
    ("pr", re.compile(r"\bgh\s+pr\s+(?:create|merge)\b")),
    ("deploy", re.compile(
        r"\bvercel\b[^\n|;&]*\s(?:--prod\b|deploy\b|promote\b)"
        r"|\bfirebase\b[^\n|;&]*\sdeploy\b"
        r"|\bsupabase\s+db\s+push\b"
        r"|\bgcloud\b[^\n|;&]*\sdeploy\b"
    )),
]

MESSAGES = {
    "ko": {
        "names": {"commit": "커밋", "push": "푸시", "pr": "PR 만들기·병합", "deploy": "배포·호스팅 DB 변경"},
        "sep": ", ",
        "line": "🛑 lofo-dev-harness 협업 규칙: {actions}은(는) 사용자가 요청하거나 확인한 때만 합니다. "
                "사용자가 이번에 직접 요청했는지 확인하고, 요청이 없었다면 실행하지 말고 먼저 물어보세요.",
    },
    "en": {
        "names": {"commit": "commit", "push": "push", "pr": "creating or merging a PR", "deploy": "deploys and hosted database changes"},
        "sep": ", ",
        "line": "🛑 lofo-dev-harness collaboration rule: {actions} only when the user asks or confirms. "
                "Check that the user asked for this; if not, do not run it and ask first.",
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

    found = [name for name, pattern in ACTIONS if pattern.search(command)]
    if not found:
        return
    msg = MESSAGES.get(cfg.get("language"), MESSAGES["en"])
    actions = msg["sep"].join(msg["names"][name] for name in found)
    print(
        json.dumps(
            {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": msg["line"].format(actions=actions)}},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
