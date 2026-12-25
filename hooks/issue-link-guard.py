#!/usr/bin/env python3
"""PreToolUse hook (Bash): block `gh pr create` when the pull request does not reference an issue.

Issue-first workflow: every piece of work starts as an issue, and its PR says `Closes #n`
(the PR that finishes the issue) or `Refs #n` (an intermediate PR). Merging a PR with a
closing keyword into the default branch closes the issue; GitHub does that by itself.

On when .harness/config.json has "workflow": {"issueFirst": true}, or when the hook runs
with --required (a repository can turn it on in its own .claude/settings.json).
`--lang ko|en` sets the message language when there is no config.

This hook blocks (so does the stage gate, scripts/stage.py): the user chose to enforce the workflow for Claude.
It only sees PRs that Claude creates with `gh`; Codex and people are not covered.
"""
import json
import os
import re
import shlex
import sys

# Only text that runs as a command counts: heredoc bodies are dropped, and the command must sit
# at the start or right after a shell separator, so a PR body or an issue comment that mentions
# the command does not trigger the hook.
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1[^\n]*\n.*?^[ \t]*\2[ \t]*$", re.S | re.M)
CMD_START = r"(?:^|[;&|(\n]|\$\()\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*"


def runnable(command):
    return HEREDOC.sub("<<heredoc", command)
PR_CREATE = re.compile(CMD_START + r"gh\s+pr\s+create\b")
# A closing keyword, or Refs / Part of, followed by #n, owner/repo#n or an issue URL.
ISSUE_REF = re.compile(
    r"(?i)\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?|refs?|references|part\s+of)\b\s*:?\s+"
    r"(?:[\w.-]+/[\w.-]+#\d+|#\d+|https://github\.com/[\w.-]+/[\w.-]+/issues/\d+)"
)
UNSEEN_BODY = ("--fill", "--fill-first", "--fill-verbose", "--web", "-w", "-f")

MESSAGES = {
    "ko": {
        "blocked": "🛑 이슈 먼저 (lofo-dev-harness): PR 본문에 이슈 연결이 없어 PR 만들기를 막았습니다. "
                   "이슈가 없으면 먼저 만들고(`gh issue create`), PR 본문에 `Closes #번호`(이 PR로 끝나는 작업) "
                   "또는 `Refs #번호`(중간 PR)를 넣어 다시 실행하세요.",
        "unseen": " `--fill`이나 `--web`으로는 본문을 확인할 수 없습니다. `--body`나 `--body-file`로 본문을 직접 넘기세요.",
        "unreadable": " 본문 파일 `{path}`을 읽지 못했습니다.",
    },
    "en": {
        "blocked": "🛑 Issue first (lofo-dev-harness): this PR does not reference an issue, so creating it was blocked. "
                   "Create the issue first if there is none (`gh issue create`), then put `Closes #n` (the PR that "
                   "finishes the work) or `Refs #n` (an intermediate PR) in the PR body and run it again.",
        "unseen": " The body cannot be checked with `--fill` or `--web`. Pass it with `--body` or `--body-file`.",
        "unreadable": " Could not read the body file `{path}`.",
    },
}


def parse_args(argv):
    required, lang = False, None
    for i, arg in enumerate(argv):
        if arg == "--required":
            required = True
        elif arg == "--lang" and i + 1 < len(argv):
            lang = argv[i + 1]
    return required, lang


def body_files(command):
    """Paths given to --body-file / -F, except '-' (stdin, already inside the command text)."""
    try:
        tokens = shlex.split(command, posix=True)
    except ValueError:
        tokens = command.split()
    paths = []
    for i, token in enumerate(tokens):
        if token in ("--body-file", "-F") and i + 1 < len(tokens):
            paths.append(tokens[i + 1])
        elif token.startswith("--body-file="):
            paths.append(token.split("=", 1)[1])
    return [p for p in paths if p != "-"]


def deny(reason):
    print(json.dumps(
        {"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }},
        ensure_ascii=False,
    ))


def main():
    required, lang = parse_args(sys.argv[1:])
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_input"), dict):
        return
    command = payload["tool_input"].get("command")
    if not isinstance(command, str) or not PR_CREATE.search(runnable(command)):
        return

    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    cfg = {}
    try:
        with open(os.path.join(root, ".harness", "config.json"), encoding="utf-8") as fh:
            loaded = json.load(fh)
        if isinstance(loaded, dict):
            cfg = loaded
    except Exception:
        pass
    workflow = cfg.get("workflow") if isinstance(cfg.get("workflow"), dict) else {}
    if not (required or workflow.get("issueFirst") is True):
        return

    msg = MESSAGES.get(cfg.get("language") or lang, MESSAGES["en"])
    if ISSUE_REF.search(command) or re.search(r"\bgh\s+pr\s+create\b[^\n|;&]*\s(?:--help|-h)\b", command):
        return

    cwd = payload.get("cwd") or root
    extra = ""
    for path in body_files(command):
        full = path if os.path.isabs(path) else os.path.join(cwd, path)
        try:
            with open(full, encoding="utf-8") as fh:
                if ISSUE_REF.search(fh.read()):
                    return
        except OSError:
            extra += msg["unreadable"].format(path=path)
    try:
        tokens = shlex.split(command)
    except ValueError:
        tokens = command.split()
    if any(t in UNSEEN_BODY for t in tokens):
        extra += msg["unseen"]
    deny(msg["blocked"] + extra)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
