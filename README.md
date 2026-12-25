# lofo-dev-harness

**만들고 싶은 서비스나 도구를, 기획부터 배포까지 같은 방식으로 만들게 해 주는 Claude Code 플러그인입니다.**

AI에게 코드를 맡기면 빨리 만들어지지만, 디자인을 건너뛰거나 확인 없이 배포하거나 같은 실수를 되풀이하기 쉽습니다. 이 하네스는 일하는 순서와 검사를 프로젝트에 심어 그런 일을 줄입니다. Claude Code가 전체를 이끌고, Codex를 함께 쓰면 구현과 리뷰를 나눠 맡습니다.

- **새로 시작할 때마다 가져다 씁니다.** 질문 몇 개에 답하면 내 스택에 맞는 규칙과 설정이 만들어집니다.
- **결정은 사람이 합니다.** 디자인 확정, 커밋, 배포는 사용자에게 확인받고 진행합니다.
- **실제로 쓰면서 고칩니다.** 사이드 프로젝트를 운영하며 겪은 문제를 규칙과 훅으로 옮기고 있습니다.

제가 새 서비스를 만들 때마다 쓰려고 만들었고, 누구나 자기 서비스를 만드는 데 쓸 수 있게 계속 다듬고 있습니다.

[English](README.en.md)

## 설치

Claude Code, git, Python 3.8 이상이 필요합니다.

```
/plugin marketplace add jylee9937/lofo-dev-harness
/plugin install lofo-dev-harness@lofo-dev-harness
```

[Codex CLI](https://github.com/openai/codex)와 GitHub CLI(`gh`)는 있으면 더 좋습니다. Codex가 없어도 Claude만으로 쓸 수 있습니다.

## 시작하기

1. 프로젝트 폴더에서 [`/lofo-dev-harness:init`](skills/init/README.md)을 실행하고 질문에 답합니다.
2. 새 작업마다 `/lofo-dev-harness:start-task`로 시작합니다.

```
/lofo-dev-harness:start-task 회원이 모임을 만들고 신청받는 기능
```

`start-task`는 브랜치를 만들고, 작업이 어느 단계에서 시작하는지 알려 줍니다.

## 작업 흐름

| 작업 | 순서 |
|---|---|
| 새 기능 | 기획 → 화면 설계 → 디자인 → 기술 설계 → 개발 → QA → 보안 관문 → 배포 |
| 디자인 수정 | 시안 수정 → 확정 → 코드 → 시안 대조 → 배포 |
| 버그 | 재현·분류 → 원인 확인 → 고치기 → QA → 배포·실제 확인 |

이슈로 일하는 법, 버그 분류, PR 본문 틀은 [작업 흐름](docs/workflow.md)에 있습니다.

## 스킬

모두 `/lofo-dev-harness:<이름>`으로 부릅니다.

| 스킬 | 이럴 때 |
|---|---|
| [`init`](skills/init/README.md) | 프로젝트에 하네스를 설치하거나 설정을 바꿀 때 |
| [`start-task`](skills/start-task/SKILL.md) | 새 작업을 시작할 때 |
| [`wireflow`](skills/wireflow/README.md) | 만들기 전에 화면과 흐름을 설계하고 검토할 때 |
| [`design-system`](skills/design-system/README.md) | 디자인 시스템을 고르고 설치할 때 |
| [`codex-delegate`](skills/codex-delegate/SKILL.md) | 구현, 리뷰, 원인 진단을 Codex에 맡길 때 |
| [`security-gate`](skills/security-gate/README.md) | 로그인, 권한, 결제, 개인정보를 건드렸거나 출시하기 전 |
| [`correct`](skills/correct/README.md) | 되풀이되는 실수를 저장소가 막게 만들 때 |

규칙이 필요한 순간에 Claude에게 알려 주는 [훅](hooks/README.md)도 함께 설치됩니다. 디자인 확정 전에 화면을 구현하는 것처럼 순서를 건너뛰는 일은, 설정에서 켜면 실제로 막습니다.

## 지금 상태

- **쓸 수 있는 것**: 사용자가 단계마다 확인하는 협업 모드. Next.js, Vite, Supabase, Firebase, Vercel은 전용 규칙이 있고, 다른 스택에는 일반 규칙이 들어갑니다.
- **만들 것**: 이 하네스만의 디자인 시스템, QA 모듈, 자율 모드, 더 많은 스택 규칙

왜 이렇게 만들었는지는 [설계 문서](docs/design.ko.md)에 있습니다.

## 개발

```bash
python3 -m unittest discover -s tests   # 테스트 (Figma 플러그인 테스트는 node 필요)
claude plugin validate . --strict       # 플러그인 검사
claude --plugin-dir .                   # 내려받은 코드로 써 보기
```

## 참고와 라이선스

[wireflow-review](https://github.com/JeongK7998/wireflow-review)에서 화면 검토 아이디어를, [pstack](https://github.com/cursor/plugins/tree/main/pstack)(MIT, Lauren Tan)에서 `correct`의 아이디어를 얻었습니다. 코드와 글은 새로 썼습니다.

[MIT](LICENSE)
