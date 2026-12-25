# 화면 설계와 UX 검토 (`wireflow`)

[하네스 소개](../../README.md) · [English](README.en.md)

Claude가 따르는 전체 절차는 [`SKILL.md`](SKILL.md)에 있습니다(영어).

[![와이어플로우 검토 보드: 단계별로 묶은 화면, 번호가 붙은 강조 경로, 화면 하나의 검토 패널](../../docs/images/wireflow-board.png)](../../docs/images/wireflow-board.png)

- **사용자 목표 하나에 파일 하나**: `design/flows/<id>.flow.json`. 담는 것:
  - 화면과 그 변형(빈 상태, 로딩, 오류, 완료)
  - 동작과 시나리오
  - 화면별 검토 표시: 기획 근거, UX 조건, 결정 대기, UX 이슈(S1~S4), 수정 요청
  기획서에 없는 화면은 *AI 추정*으로 표시됩니다. 스키마: [`schemas/flow.schema.json`](../../schemas/flow.schema.json). 예시: [`examples/flows/study-group.flow.json`](../../examples/flows/study-group.flow.json).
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
