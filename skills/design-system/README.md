# 디자인 시스템 (`design-system`)

[하네스 소개](../../README.md) · [English](README.en.md)

Claude가 따르는 전체 절차는 [`SKILL.md`](SKILL.md)에 있습니다(영어).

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
