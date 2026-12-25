# 훅

[하네스 소개](../README.md) · [English](README.en.md)

`PreToolUse` 훅은 하네스 규칙이 필요한 순간에 Claude에게 다시 알려 줍니다. "막음"이라고 적힌 둘만 실제로 막고 나머지는 알리기만 합니다. `.harness/config.json`이 없는 프로젝트에서는 아무것도 하지 않습니다.

- **Codex 먼저**: Codex를 쓰는 프로젝트에서 소스 파일을 고치기 직전에 알려 줍니다. 20줄 이하의 작은 수정은 건너뛰고, 백엔드 민감 경로에서는 크기와 상관없이 더 강하게 알려 줍니다.
- **보안 관문 대상**: 보안 민감 경로를 고치기 직전에 Codex 사용 여부와 관계없이 알려 줍니다.
- 위 두 알림은 세션마다 파일 하나에 한 번만 뜹니다.
- **먼저 묻기**: `git commit`, `git push`, `gh pr create|merge`, 배포(`vercel --prod`, `firebase deploy`, `supabase db push`, `gcloud … deploy`) 직전에, 사용자가 요청한 때만 한다는 규칙을 알려 줍니다. `gh pr create` 직전에는 종류별 PR 본문 틀도 함께 알려 줍니다.
- **이슈 먼저** (막음): 이슈 먼저 작업하기(`workflow.issueFirst`)를 켜면, PR 본문에 `Closes #번호`나 `Refs #번호`가 없는 `gh pr create`를 막습니다. Claude가 만드는 PR에만 적용되고, Codex나 사람이 만든 PR은 막지 못합니다.
- **단계 관문** (막음): `workflow.stageGate`를 켜면 `feat`·`design` 작업에서 디자인 확정 전의 화면 코드 수정, 시안 대조 없는 PR, 차이나 보안 GO가 남은 병합·배포를 막습니다. 자세한 내용은 [단계 관문](#단계-관문-workflowstagegate)에 있습니다.
- 이 훅들은 실제로 실행되는 명령만 봅니다. PR 본문이나 이슈 댓글에 명령 이름이 적혀 있기만 한 것은 세지 않습니다.

## 단계 관문 (`workflow.stageGate`)

새 기능과 디자인 수정이 순서를 건너뛰지 못하게 막습니다. init에서 켜거나 설정에 `"workflow": {"stageGate": true}`를 넣습니다.

| 언제 | 막는 조건 (`feat`·`design` 브랜치) |
|---|---|
| 화면 코드를 고칠 때 | 디자인이 확정되지 않았거나, 수정 요청으로 다시 열렸다 |
| PR을 만들 때 (초안 PR은 제외) | 지금 화면 코드를 시안과 대조한 기록이 없다 |
| 병합·운영 배포할 때 | 시안과 다른 곳이 남았거나, 필요한 보안 GO가 없다 |

- `fix`와 `chore`는 막지 않습니다. 화면 코드를 건드리지 않는 기능도 디자인 단계에 걸리지 않습니다.
- 단계 기록은 `.harness/work/<브랜치>.json`에 남고, Claude가 `scripts/stage.py`로 씁니다. 디자인 확정과 건너뛰기에는 사용자가 한 말을 함께 적습니다.
- 디자인이 확정된 뒤 화면을 바꾸자는 말이 나오면, 시안부터 다시 열라고 Claude에게 알려 줍니다.
- 화면 코드로 볼 파일은 `workflow.screenCode`(정규식 목록)로 바꿀 수 있습니다.
- **하네스를 설치하지 않은 저장소**에서는 `scripts/stage.py` 한 파일을 복사하고, `.claude/settings.json`의 `PreToolUse`(`Edit|Write|MultiEdit`, `Bash`)와 `UserPromptSubmit`에 `python3 "$CLAUDE_PROJECT_DIR/<복사한 위치>/stage.py" hook --required --lang ko`를 넣습니다. 이때 보안 GO 확인은 `security.py`도 옆에 복사해야 작동합니다.
- **한계**: 훅은 기록이 있는지만 봅니다. 내용이 맞는지는 보장하지 못합니다. Codex, 사람, 셸 명령이 고친 화면 코드는 그 자리에서 막지 못하고 PR을 만들 때 걸립니다. GitHub 웹에서 하는 병합과 `git merge`는 막지 못합니다.
