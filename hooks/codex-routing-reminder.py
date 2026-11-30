#!/usr/bin/env python3
"""PreToolUse hook: Codex-first and security-gate reminders for lofo-dev-harness projects.

Runs on Edit/Write/MultiEdit in projects that have .harness/config.json:
- Source file and Codex enabled: delegate implementation, review and diagnosis to Codex
  first, with the configured model and effort.
- Security-sensitive path (auth, permissions, money, uploads, migrations, env files, plus
  security.sensitive patterns), with or without Codex: the change needs GO from the
  security gate before merge or deploy.

Quiet on purpose, so the reminder is read when it shows up:
- Small edits (SMALL_EDIT_LINES or fewer changed lines) outside backend paths get no Codex
  reminder. The harness lets Claude make simple, mechanical changes directly.
- Each reminder shows once per file per session (needs the hook payload's session_id).

Non-blocking on purpose: when Codex is unavailable the harness lets Claude edit directly,
so a hard deny would contradict it. Always exits 0 and stays silent without the harness.
"""
import hashlib
import json
import os
import re
import sys
import tempfile

SMALL_EDIT_LINES = 20

DEFAULT_CODE = [r"\.(ts|tsx|js|jsx|mjs|cjs|py|go|rs|java|kt|swift|rb|php|sql)$"]
DEFAULT_EXCLUDE = [
    r"(^|/)(docs|\.harness|\.claude|\.agents|node_modules|\.next|dist|build|coverage)/",
    r"\.d\.ts$",
]
DEFAULT_BACKEND = [
    r"(^|/)(supabase|migrations|prisma)/",
    r"\.sql$",
    r"/api/",
    r"actions?\.(ts|js)$",
    r"server-only",
    r"webhook",
    r"(^|/)functions/",
]

DEFAULT_SECURITY = [
    r"(^|/)(auth|login|logout|sign-?in|sign-?up|session|password|oauth|callback)(/|\.|-|_)",
    r"(^|/)(middleware|proxy)\.(ts|js)$",
    r"(^|/)(polic(y|ies)|rls|roles?|permissions?|admin)(/|\.|-|_)",
    r"(payment|checkout|billing|donat|invoice|refund|subscription|webhook)",
    r"(upload|attachment|avatar)",
    r"(^|/)(supabase/migrations|migrations|prisma)/",
    r"(^|/)\.env",
    r"(^|/)(firestore|storage|database)\.rules",
]
SECURITY_EXCLUDE = [r"^(docs|\.harness|\.claude|\.agents|node_modules)/", r"\.md$", r"(^|/)\.env\.(example|sample|template)$"]

MESSAGES = {
    "ko": {
        "head": "⚠️ Codex 우선 (lofo-dev-harness): 이 소스 파일을 직접 고치기 전에 확인하세요.",
        "target": "대상: {path}",
        "route": "구현·리뷰·진단은 먼저 Codex에 맡기고 결과를 검수·통합하세요. /lofo-dev-harness:codex-delegate, 모델 {model}, effort {effort} (모델을 빼면 Codex 전역 기본값으로 바뀝니다).",
        "backend": "백엔드 민감 경로입니다. 개념과 선택지를 먼저 설명하고 사용자와 함께 정한 뒤 진행하세요.",
        "allow": "그대로 진행해도 되는 경우: 작은 연결·통합 수정, Codex 결과의 정합 수정, Codex를 쓸 수 없을 때 (대체 순서: {fallback}). 이 알림은 이 세션에서 이 파일에 한 번만 뜹니다.",
        "security": "🔒 보안 관문 대상 경로입니다 ({path}). 병합·배포 전에 /lofo-dev-harness:security-gate에서 GO를 받아야 합니다.",
    },
    "en": {
        "head": "⚠️ Codex first (lofo-dev-harness): check before editing this source file directly.",
        "target": "Target: {path}",
        "route": "Delegate implementation, review and diagnosis to Codex first, then verify and integrate the result. Use /lofo-dev-harness:codex-delegate with model {model} and effort {effort} (omitting the model falls back to Codex's global default).",
        "backend": "Backend-sensitive path. Explain the concepts and options first and decide together with the user before proceeding.",
        "allow": "Fine to proceed directly for: small wiring or integration edits, fixing up Codex output, or when Codex is unavailable (fallback order: {fallback}). This reminder shows once per file in this session.",
        "security": "🔒 Security gate path ({path}). Get GO from /lofo-dev-harness:security-gate before merging or deploying.",
    },
}


def matches(patterns, path):
    for pattern in patterns:
        try:
            if re.search(pattern, path):
                return True
        except (re.error, TypeError):
            continue
    return False


def count_lines(text):
    return len(text.splitlines()) if isinstance(text, str) else 0


def edit_size(tool_input):
    """Lines this call changes, or None when the tool input does not tell."""
    edits = tool_input.get("edits")
    if isinstance(edits, list):  # MultiEdit
        total = 0
        for edit in edits:
            if not isinstance(edit, dict) or edit.get("replace_all"):
                return None
            total += max(count_lines(edit.get("old_string")), count_lines(edit.get("new_string")), 1)
        return total
    if "old_string" in tool_input or "new_string" in tool_input:  # Edit
        if tool_input.get("replace_all"):
            return None
        return max(count_lines(tool_input.get("old_string")), count_lines(tool_input.get("new_string")), 1)
    if "content" in tool_input:  # Write
        return count_lines(tool_input.get("content"))
    return None


def state_file(session_id):
    if not isinstance(session_id, str) or not session_id:
        return None
    safe = re.sub(r"[^A-Za-z0-9_-]", "", session_id)[:64]
    if not safe:
        safe = hashlib.sha256(session_id.encode("utf-8")).hexdigest()[:32]
    return os.path.join(tempfile.gettempdir(), "lofo-dev-harness", "reminded-" + safe + ".json")


def load_seen(path):
    if not path:
        return set()
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except Exception:
        return set()
    return {item for item in data if isinstance(item, str)} if isinstance(data, list) else set()


def save_seen(path, seen):
    if not path:
        return
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = "{}.{}.tmp".format(path, os.getpid())
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(sorted(seen), fh)
        os.replace(tmp, path)
    except Exception:
        pass


def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        return
    if not isinstance(payload, dict):
        return
    tool_input = payload.get("tool_input") or {}
    if not isinstance(tool_input, dict):
        return
    file_path = tool_input.get("file_path") or ""
    if not isinstance(file_path, str) or not file_path:
        return

    root = os.environ.get("CLAUDE_PROJECT_DIR") or payload.get("cwd") or os.getcwd()
    try:
        with open(os.path.join(root, ".harness", "config.json"), encoding="utf-8") as fh:
            cfg = json.load(fh)
    except Exception:
        return
    if not isinstance(cfg, dict):
        return

    root_real = os.path.realpath(root)
    target = file_path if os.path.isabs(file_path) else os.path.join(root, file_path)
    rel = os.path.relpath(os.path.realpath(target), root_real).replace(os.sep, "/")
    if rel == ".." or rel.startswith("../"):
        return

    msg = MESSAGES.get(cfg.get("language"), MESSAGES["en"])
    lines = []
    seen_path = state_file(payload.get("session_id"))
    seen = load_seen(seen_path)
    shown = []

    # Codex-first reminder: source files only, and only when Codex is enabled.
    codex = (cfg.get("models") or {}).get("codex") or {}
    routing = cfg.get("codexRouting") or {}
    if (codex.get("enabled") is True
            and matches(routing.get("code") or DEFAULT_CODE, rel)
            and not matches(routing.get("exclude") or DEFAULT_EXCLUDE, rel)):
        backend = matches(routing.get("backend") or DEFAULT_BACKEND, rel)
        size = edit_size(tool_input)
        small = size is not None and size <= SMALL_EDIT_LINES
        key = "codex|{}|{}".format(root_real, rel)
        if (backend or not small) and key not in seen:
            fallback = " → ".join((cfg.get("models") or {}).get("claudeFallback") or []) or "Claude"
            lines += [
                msg["head"],
                msg["target"].format(path=rel),
                msg["route"].format(model=codex.get("model", "?"), effort=codex.get("effort", "?")),
            ]
            if backend:
                lines.append(msg["backend"])
            lines.append(msg["allow"].format(fallback=fallback))
            shown.append(key)

    # Security-gate reminder: any file type, whether or not Codex is enabled.
    security = cfg.get("security") or {}
    key = "security|{}|{}".format(root_real, rel)
    if (key not in seen
            and not matches(SECURITY_EXCLUDE, rel)
            and matches(DEFAULT_SECURITY + list(security.get("sensitive") or []), rel)):
        lines.append(msg["security"].format(path=rel))
        shown.append(key)

    if shown:
        save_seen(seen_path, seen | set(shown))
    if not lines:
        return
    print(
        json.dumps(
            {"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "\n".join(lines)}},
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
    sys.exit(0)
