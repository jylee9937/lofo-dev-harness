# lofo-dev-harness

**Claude Code를 오케스트레이터로**, **Codex를 구현·리뷰 워커로** 두고 소프트웨어를 만들 때 쓰는 공용 개발 하네스입니다.

실제로 운영한 사이드 프로젝트 세 개의 하네스를 합쳤습니다. 프로젝트마다 복사하던 규칙·훅·스킬·스크립트가 서로 갈라지는 문제를 없애는 것이 가장 큰 목표입니다.

> **상태: v0.8.** 협업 모드 프로젝트에서 쓸 수 있습니다. 디자인 시스템(Astryx 또는 shadcn/ui) 세팅, 와이어플로우로 화면을 설계하고 UX를 검토하는 기능, 보안 관문, 반복되는 실수를 막는 `correct`, 이슈 먼저 작업하기, 그리고 하네스로 처음 만든 서비스에서 얻은 배포·운영 규칙이 들어 있습니다. Next.js·Vite·Supabase·Firebase·Vercel은 전용 프리셋이 있고, 다른 스택은 일반 규칙이 들어갑니다. 자율 모드, QA 모듈, 추가 프리셋이 다음 순서입니다. 설계는 [`docs/design.ko.md`](docs/design.ko.md)에 있습니다. [English README](README.en.md)

## 설치

Claude Code 2.1.275 이상:

```
/plugin install lofo-dev-harness --marketplace jylee9937/lofo-dev-harness
```

이전 버전:

```
/plugin marketplace add jylee9937/lofo-dev-harness
/plugin install lofo-dev-harness@lofo-dev-harness
```

**필요한 것:**
- Claude Code, git, Python 3.8 이상 (표준 라이브러리만 씁니다)
- 선택:
  - [Codex CLI](https://github.com/openai/codex) 또는 Claude Code용 Codex 플러그인
  - PR을 만들 때 GitHub CLI(`gh`)

## 사용법

| 명령 | 하는 일 |
|---|---|
| `/lofo-dev-harness:init` | 문서 언어, 운영 모드, 프레임워크, DB, 배포 방식, 디자인 시스템, 통과 검사 명령, 함께 쓸 도구, Codex 모델을 하나씩 묻습니다. 그 답으로 `.harness/config.json`을 쓰고 하네스 파일을 만듭니다. 설정을 직접 고친 뒤에는 `--refresh`로 다시 실행합니다. |
| `/lofo-dev-harness:start-task <작업 설명>` | 커밋하지 않은 변경을 확인하고, 기본 브랜치를 최신으로 받고, 브랜치 이름을 제안해 만듭니다. 이슈 먼저 작업하기를 켠 프로젝트에서는 이슈를 고르거나 만들고 브랜치 이름에 번호를 넣습니다. 그다음 하네스를 불러오고 작업이 어느 단계에서 시작하는지 알려 줍니다. |
| `/lofo-dev-harness:codex-delegate <작업>` | 구현·리뷰·진단을 설정의 모델과 effort로 Codex에 맡깁니다. 결과를 받으면 실제 결과를 찾아 diff를 확인하고 검사를 돌립니다. |
| `/lofo-dev-harness:security-gate [--launch]` | 인증, 권한, 돈, 비밀값, 개인정보, 업로드, webhook, 권한 마이그레이션을 바꾸는 변경에 씁니다. 자동 검사와 체크리스트를 거친 뒤 독립 검토자(Codex 우선)가 읽기 전용으로 보고 GO/NO-GO를 판정하며, 결과를 기록합니다. GO 전에는 병합하지 않습니다. |
| `/lofo-dev-harness:design-system [astryx\|shadcn\|other]` | 프로젝트에 맞는 디자인 시스템을 추천하고, 그 라이브러리의 CLI로 설치합니다. `AGENTS.md`로 Claude와 Codex에 연결하고, `design/system.md`를 쓰고, 하네스 문서에 디자인 시스템 규칙을 넣습니다. |
| `/lofo-dev-harness:wireflow [흐름]` | 요구사항을 와이어플로우로 옮기고 구조 문제를 검사합니다. 그다음 UX를 검토하고, 검토 보드를 만들고, 같은 화면과 검토 표시를 Figma·Pencil·기타 디자인 도구에 그립니다. |
| `/lofo-dev-harness:correct [범위]` | 저장소에서 반복되는 실수를 찾아, 고른 하나를 기계가 막게 만듭니다. 지금 있는 검사가 그 실수를 정말 잡는지 세 가지로 시험하고(과거·현재·변형), 고른 후보를 가장 강한 방법(구조, 타입, 린트, 테스트, 문서 순)으로 만든 뒤 같은 시험을 시험 예시로 남겨 증명합니다. 사용자가 부를 때만 실행됩니다. |

`PreToolUse` 훅은 하네스 규칙이 필요한 순간에 Claude에게 다시 알려 줍니다. "막음"이라고 적힌 둘만 실제로 막고 나머지는 알리기만 합니다. `.harness/config.json`이 없는 프로젝트에서는 아무것도 하지 않습니다.
- **Codex 먼저**: Codex를 쓰는 프로젝트에서 소스 파일을 고치기 직전에 알려 줍니다. 20줄 이하의 작은 수정은 건너뛰고, 백엔드 민감 경로에서는 크기와 상관없이 더 강하게 알려 줍니다.
- **보안 관문 대상**: 보안 민감 경로를 고치기 직전에 Codex 사용 여부와 관계없이 알려 줍니다.
- 위 두 알림은 세션마다 파일 하나에 한 번만 뜹니다.
- **먼저 묻기**: `git commit`, `git push`, `gh pr create|merge`, 배포(`vercel --prod`, `firebase deploy`, `supabase db push`, `gcloud … deploy`) 직전에, 사용자가 요청한 때만 한다는 규칙을 알려 줍니다. `gh pr create` 직전에는 종류별 PR 본문 틀도 함께 알려 줍니다.
- **이슈 먼저** (막음): 이슈 먼저 작업하기(`workflow.issueFirst`)를 켜면, PR 본문에 `Closes #번호`나 `Refs #번호`가 없는 `gh pr create`를 막습니다. Claude가 만드는 PR에만 적용되고, Codex나 사람이 만든 PR은 막지 못합니다.
- **단계 관문** (막음): `workflow.stageGate`를 켜면 `feat`·`design` 작업에서 디자인 확정 전의 화면 코드 수정, 시안 대조 없는 PR, 차이나 보안 GO가 남은 병합·배포를 막습니다. 자세한 내용은 [단계 관문](#단계-관문-workflowstagegate)에 있습니다.
- 이 훅들은 실제로 실행되는 명령만 봅니다. PR 본문이나 이슈 댓글에 명령 이름이 적혀 있기만 한 것은 세지 않습니다.

### 보안 관문 (`security-gate`)

- **`python3 scripts/security.py`** (표준 라이브러리만)에는 명령이 다섯 개 있습니다.
  - `scope`: 변경이 대상인지 판단합니다. 글 문서와 화면 흐름 파일(`.md`, `.txt`, `.flow.json`)은 경로로만 판단해서, 결제를 언급한 계획 문서 때문에 관문이 열리지 않습니다.
  - `scan`: 바뀐 파일(또는 `--all`로 전체)에서 의심 지점을 찾습니다.
    - 비밀값과 git에 올라간 `.env`. Supabase `service_role` 키도 잡고, 공개용 anon 키는 무시합니다.
    - SQL·Supabase 필터 인젝션
    - 인증 확인이나 입력 검증이 보이지 않는 서버 진입점
    - 크기·형식 제한 없는 업로드, 시도 제한 없는 로그인
    - 비밀번호에 쓴 빠른 해시, 서명 검증 없는 webhook
    - RLS 없는 테이블, `search_path` 없는 `security definer`, `anon`에게 준 쓰기 권한
    모든 출력에서 비밀값은 가려집니다.
  - `audit`: npm·pnpm 의존성 감사를 기준 수준과 비교합니다.
  - `prompt`: 검토 지시문을 만듭니다.
  - `verdict`: 검토자의 GO/NO-GO를 읽습니다.
- **체크리스트**: [`skills/security-gate/references/checklist.md`](skills/security-gate/references/checklist.md)는 항상 출시 전 필수 다섯 가지로 시작합니다.
  1. 서버에서 입력 검증 (SQL 인젝션)
  2. 로그인 시도 제한 (무차별 대입)
  3. 비밀번호 해시
  4. 업로드 형식·크기 제한
  5. 의존성 취약점 점검
- **Codex가 검토할 수 없을 때** (기본값 `security.substitute: allow`): 작성자의 결론을 모르는 Claude 독립 검토자가 대신 보고, 그 GO로 진행합니다. PR에 Codex 대신 Claude가 검토했다고 적고, 한도가 풀리면 같은 지시문으로 Codex가 다시 봅니다. `hold`로 두면 그 GO는 임시이고, 병합은 Codex GO나 사용자의 직접 허락을 기다립니다.
- **검토 후 받아들인 오탐**은 그 파일에 `// security-ok: <규칙> <이유>` 주석을 달아 넘깁니다.

### 디자인 시스템 (`design-system`)

몇 분 안에 실제 디자인 시스템 위에서 시작합니다. Claude와 Codex가 만드는 화면이 같은 모습을 갖게 됩니다.

| | [Astryx](https://astryx.atmeta.com/) | [shadcn/ui](https://ui.shadcn.com/) |
|---|---|---|
| 무엇인가 | Meta의 오픈소스 React 디자인 시스템(MIT). 테마, 페이지 템플릿, 코딩 에이전트용 CLI가 있습니다. 베타(0.x) | 컴포넌트 코드를 프로젝트에 복사해 쓰는 Tailwind 기반 도구(MIT). 프리셋, MCP, 공식 skill이 있습니다. 안정적 |
| 이럴 때 추천 | 새 React 19 프로젝트, 또는 프레임워크 시작 파일만 있는 프로젝트 | Tailwind로 만든 화면이 이미 있을 때, React 19 미만일 때, 안정성이 먼저일 때 |

- **상황별 추천**: 이미 쓰는 라이브러리가 있으면 그대로 두고, 요청이 없으면 옮기지 않습니다. 다른 라이브러리(MUI, Mantine, Chakra UI 등)는 `other`로 기록하고 일반 규칙을 적용합니다.
- **라이브러리의 CLI로 설치**합니다. 계획을 먼저 보여 줍니다.
  - Astryx: 버전을 정확히 고정해 코어와 CLI 설치 → `AGENTS.md`에 에이전트 안내 → 테마 → 레이어 순서를 맞춘 전역 CSS와 `<Theme>` → 지원 브라우저 결정(오래된 Safari는 메뉴·툴팁 위치를 못 잡음) → `astryx doctor`
  - shadcn/ui: 템플릿, base, 프리셋을 플래그로 넘겨 `shadcn init` → 프리셋 코드 기록
- **에이전트 안내는 한 벌만 둡니다**: Astryx 블록은 `AGENTS.md`에만 들어갑니다(`--agent-docs-path AGENTS.md`). 하네스 블록 옆에 놓이고, `CLAUDE.md`가 이 파일을 가져오므로 Claude와 Codex가 같은 내용을 읽습니다.
- **규칙이 곳곳에 들어갑니다**:
  - `AGENTS.md`: 화면은 디자인 시스템의 컴포넌트와 토큰으로 만들고, 새로 만들기 전에 먼저 찾아봅니다.
  - `docs/dev-harness.md` §5: 라이브러리별 규칙
  - `design/system.md`: 버전, 테마, 토큰, 커스터마이즈 기록, 디자인 시스템에 없는 것
- 사용자 전역 설정이나 외부에서 운영하는 MCP 서버는 요청이 있을 때만 추가합니다.

### 화면 설계와 UX 검토 (`wireflow`)

[![와이어플로우 검토 보드: 단계별로 묶은 화면, 번호가 붙은 강조 경로, 화면 하나의 검토 패널](docs/images/wireflow-board.png)](docs/images/wireflow-board.png)

- **사용자 목표 하나에 파일 하나**: `design/flows/<id>.flow.json`. 담는 것:
  - 화면과 그 변형(빈 상태, 로딩, 오류, 완료)
  - 동작과 시나리오
  - 화면별 검토 표시: 기획 근거, UX 조건, 결정 대기, UX 이슈(S1~S4), 수정 요청
  기획서에 없는 화면은 *AI 추정*으로 표시됩니다. 스키마: [`schemas/flow.schema.json`](schemas/flow.schema.json). 예시: [`examples/flows/study-group.flow.json`](examples/flows/study-group.flow.json).
- **`python3 scripts/flow.py check`**가 잡는 것:
  - 끊긴 링크와 아직 없는 도착 화면
  - 도달할 수 없는 화면과 막다른 화면
  - 끝까지 갈 수 없는 구간
  - 복구 동작이 없는 오류 화면, 빠진 빈 상태·입력 오류 화면
  - 화살표와 맞지 않는 시나리오
- **`python3 scripts/flow.py build`**는 네트워크나 다른 의존성 없이 혼자 열리는 HTML 보드 한 파일을 만듭니다. 보드에서 할 수 있는 것:
  - 경로를 골라 번호 붙은 화살표로 강조
  - 화면을 눌러 검토 표시 보기
  - 와이어프레임과 내보낸 시안 이미지를 바꿔 가며 보기
  - 화면마다 수정 요청을 적고, 한 번에 복사해 AI에게 넘기기
- **디자인 도구**: 같은 화면·번호·화살표·검토 표시를 Figma나 Pencil에 그립니다. 다른 도구는 화면 이미지를 내보내 보드에서 함께 봅니다.
- **통과 기준**: 검사에서 S1/S2가 없고, 결정이 모두 정리됐고, 사용자가 보드를 검토하면 화면 설계 단계를 통과합니다.
- **단계별 정본**: 시안을 그리기 전까지는 흐름 파일이 정본입니다. 통과 기준을 넘으면 화면 모양의 정본을 디자인 도구로 옮길지 묻습니다(`integrations.designSource: "tool"`). 그 뒤로 화면 변경은 디자인 도구 → 흐름 파일 → 코드 → 시안과 맞대 검수 순서입니다. 행사 중 급한 수정은 코드를 먼저 내보내고, 핸드오프에 맞출 일을 남깁니다.
- **Figma 글꼴**: Figma 자동 작업은 내 컴퓨터에만 설치된 글꼴을 불러오지 못할 수 있습니다. 그때는 Claude가 대체 글꼴로 그리고, 작은 개발용 플러그인(`templates/figma/font-swap/`)으로 Figma 앱에서 원래 글꼴로 되돌립니다.

### 이슈로 일하기 (`workflow.issueFirst`)

GitHub에서 흔히 쓰는 방식 그대로, 작업을 이슈 단위로 관리합니다. init에서 켜거나 설정에 `"workflow": {"issueFirst": true}`를 넣습니다.

1. **기능 하나 = 이슈 하나.** 새 작업은 이슈부터 만듭니다. `start-task`가 열린 이슈 중 맞는 것을 고르거나 작업 종류에 맞는 틀로 새로 만들고, 브랜치 이름에 번호를 넣습니다(`feat/12-…`).
   - `feat`: 목표 · 정한 것 · 끝난 기준 · 할 일
   - `design`: 바꾸고 싶은 것 · 정한 것 · 끝난 기준 · 할 일 (그대로 둘 것은 있을 때만)
   - `fix`: 무슨 일이 있었나 · 다시 일으키는 방법 · 기대한 동작 · 할 일 (원인·제안·나눈 작업은 있을 때만)
   - `chore`: 왜 필요한가 · 바꿀 것 · 할 일 (그대로 둘 것은 있을 때만)
   - 틀 파일은 `templates/<언어>/issue.md`입니다. GitHub 웹에서 이슈를 만들 때 뜨는 틀(`.github/ISSUE_TEMPLATE/`)은 만들지 않습니다.
2. **이슈에 진행 상황**: 본문에 그 작업에 필요한 단계만 체크리스트로 둡니다(기획, 화면 설계, 디자인, 기술 설계, 개발, QA, 보안 관문, 배포). 단계가 끝나면 체크하고, 결과물 링크를 담은 댓글을 남깁니다. 이슈 목록만 봐도 어디까지 왔는지 보입니다.
3. **PR이 이슈를 닫음**: 마지막 PR 본문에 `Closes #번호`, 중간 PR에는 `Refs #번호`를 적습니다. 병합하면 GitHub가 이슈를 닫습니다.
4. **강제**: 이슈 연결이 없는 PR은 훅이 만들지 못하게 막습니다.

이 흐름을 켜면 이슈 만들기와 진행 댓글은 따로 묻지 않습니다. 커밋·푸시·PR·병합은 여전히 요청할 때만 합니다.

### 버그가 들어왔을 때

고치기 전에 먼저 분류합니다. 기준은 "원래 이렇게 하기로 정했는가"입니다. 장애, 문제, 변경을 나눠 다루는 널리 쓰는 방식을 작은 팀에 맞게 줄인 것입니다.

| 확인한 것 | 가는 길 |
|---|---|
| 정한 대로 동작하지 않는다 | `fix`: 재현·분류 → (급하면) 먼저 막기 → 원인 확인 → 고치기 → QA → 보안 관문 → 배포·실제 확인 |
| 정한 대로지만 정책을 바꾸고 싶다 | 새 이슈로 떼어 `feat` 순서 |
| 정한 대로지만 모양을 바꾸고 싶다 | 새 이슈로 떼어 `design` 순서 |
| 자료·설정·사용법이 문제다 | 확인받고 고치거나 안내 |

고치는 도중에 정책이나 디자인까지 바꿔야 하면, 버그 PR에는 정한 동작으로 되돌리는 것만 담고 나머지는 새 이슈로 나눕니다. 분류는 Claude가 규칙에 따라 하고, 훅으로 막지는 않습니다.

### 단계 관문 (`workflow.stageGate`)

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

### PR 본문 틀

PR마다 왜 바꿨고 어떻게 확인했는지를 같은 자리에서 찾을 수 있게, 커밋 종류별로 틀을 정해 둡니다(`templates/<언어>/pr.md`). 항목 제목과 내용은 프로젝트 언어로 씁니다.

| 종류 | 항상 쓰는 항목 | 쓸 내용이 있을 때만 |
|---|---|---|
| `feat` | 왜 · 바뀐 것 · 확인 | 범위 · 트레이드오프 · 영향 범위 |
| `design` | 왜 · 바뀐 화면 · 시안 대조 · 확인 | 범위 · 영향 범위 |
| `fix` | 문제 · 고친 방법 · 확인 | 범위 · 영향 범위 |
| `chore` (`docs`·`refactor`·`test` 포함) | 왜 · 바뀐 것 · 확인 | 범위 · 영향 범위 |

`AGENTS.md`와 개발 하네스 §3에 들어가고, 훅이 PR을 만들기 직전에 다시 알려 줍니다. 형식 때문에 PR을 막지는 않습니다. 이미 하네스를 쓰는 프로젝트는 플러그인을 업데이트한 뒤 `/lofo-dev-harness:init --refresh`로 문서를 갱신하세요.

### 반복되는 실수 막기 (`correct`)

같은 실수가 다시 나지 않도록 저장소가 막게 만듭니다.

1. **증거 모으기**: 버그 기록(프로젝트 지침에서 위치를 찾고, 없으면 검색), 되돌린 커밋, 수정 커밋, 리뷰 코멘트, 임시방편 주석을 읽고, 읽은 것과 못 읽은 것을 보고합니다.
2. **원인으로 묶기**: 증상이나 폴더가 아니라 원인으로 묶습니다. 서로 다른 사건이 두 번 이상이면 반복입니다.
3. **지금 있는 검사 시험하기**: 고치기 전 코드에서는 실패(과거), 지금 코드에서는 통과(현재), 같은 실수를 다른 곳에 넣으면 실패(변형)하는지 봅니다. 셋 다 맞으면 이미 막힌 실수로 봅니다. 가벼운 방법부터 씁니다: 옛 파일만 꺼내 검사 → 사용자 변경이 없는 파일에서 고친 부분만 잠깐 되돌렸다 바로 복구 → 임시 worktree는 마지막 수단.
4. **가장 강한 방법 고르기**: 구조 → 타입 → 대신 쓸 것을 알려 주는 린트·CI → 테스트 순으로 따지고, 문서는 기계가 판단할 수 없는 것만 씁니다.
5. **후보를 보여 주고 멈추기**: 반복된 실수 최대 3개와, 한 번이지만 피해가 큰 것 최대 1개를 보여 줍니다. 고르기 전에는 저장소를 바꾸지 않습니다. 고르지 않은 후보는 이슈로 남겨 둘지 묻습니다.
6. **고른 하나를 만들고 증명하기**: **후보 하나 = 이슈 하나 = 커밋 하나 = PR 하나**입니다. 고른 후보로 이슈를 만들고(실수, 증거, 세 시험 결과, 고른 방법), 이슈 번호 브랜치에서 작업한 뒤, 장치·시험 예시·기록을 커밋 하나에 담아 `Closes #번호` PR로 냅니다. 같은 세 시험으로 증명합니다. 과거 실수와 변형은 새 장치의 시험 예시(린트 규칙 예시, `@ts-expect-error` 타입 시험, 회귀 테스트)로 남겨 CI가 계속 증명하게 합니다. 그다음 검사를 돌리고, 인증·권한·결제·개인정보를 건드리면 보안 관문을 거칩니다. 건드린 파일은 원래대로 돌려놓고, 사용자의 변경은 그대로 둡니다.

### init이 만드는 파일

| 파일 | 내용 |
|---|---|
| `.harness/config.json` | 모델명, 통과 검사 명령, QA 포트, 라우팅 패턴을 모은 단일 설정. 커밋합니다. |
| `AGENTS.md` | `<!-- lofo-dev-harness:start -->`와 `<!-- lofo-dev-harness:end -->` 사이의 하네스 블록. Claude와 Codex가 같이 읽습니다. |
| `CLAUDE.md` | `@AGENTS.md` 가져오기 |
| `docs/dev-harness.md` | 역할, 프로세스, 스택·디자인 시스템 규칙, 백엔드 협업, 검사, 기록, 배포와 운영(배포 순서, 실제 자료 수정, 현장 피드백, 마무리) 규칙 (관리 블록) |
| `.gitignore` | 내 컴퓨터에만 해당하는 값을 담는 `.harness/config.local.json`, `.harness/local/` |

다시 렌더링해도 마커 안쪽만 바뀝니다. 마커 바깥에 직접 쓴 내용은 그대로 남습니다.

## 설정

- 스키마: [`schemas/harness-config.schema.json`](schemas/harness-config.schema.json)
- 예시: [협업 모드, Next.js + Supabase + Vercel](examples/nextjs-supabase-vercel.config.json), [자율 모드](examples/autonomous.config.json)

로컬 경로처럼 내 컴퓨터에만 해당하는 값은 `config.json`에 넣지 않습니다. git에서 제외되는 `.harness/config.local.json`에 둡니다.

## 개발

```bash
python3 -m unittest discover -s tests       # 렌더러·훅·와이어플로우·보안·Figma 플러그인 테스트 (플러그인 테스트는 node 필요)
claude plugin validate . --strict           # 플러그인·마켓플레이스 매니페스트 검사
claude --plugin-dir .                       # 로컬 체크아웃으로 플러그인 써 보기
```

## 참고

와이어플로우 검토 아이디어는 [wireflow-review](https://github.com/JeongK7998/wireflow-review)에서 영감을 받았습니다. 여기의 모델, 검사기, 보드는 코드를 가져오지 않고 새로 만든 것입니다.

`correct` 스킬은 [pstack](https://github.com/cursor/plugins/tree/main/pstack)의 `/correct`(MIT, Lauren Tan)에서 영감을 받았습니다. 글은 새로 썼고, 현재·변형 시험과 사용자가 고를 때까지 멈추는 단계를 더했습니다.

## 라이선스

[MIT](LICENSE)
