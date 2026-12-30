# 하네스 설치와 설정 (`init`)

[하네스 소개](../../README.md) · [English](README.en.md)

하나씩 묻고, 그 답으로 프로젝트에 하네스 파일을 만듭니다. 설정을 직접 고쳤거나 플러그인을 업데이트했으면 `--refresh`로 다시 실행합니다.

Claude가 따르는 전체 절차는 [`SKILL.md`](SKILL.md)에 있습니다(영어).

## 만드는 파일

| 파일 | 내용 |
|---|---|
| `.harness/config.json` | 모델명, 통과 검사 명령, QA 포트, 라우팅 패턴을 모은 단일 설정. 커밋합니다. |
| `AGENTS.md` | `<!-- lofo-dev-harness:start -->`와 `<!-- lofo-dev-harness:end -->` 사이의 하네스 블록. Claude와 Codex가 같이 읽습니다. |
| `CLAUDE.md` | `@AGENTS.md` 가져오기 |
| `docs/dev-harness.md` | 역할, 프로세스, 스택·디자인 시스템 규칙, 백엔드 협업, 검사, 기록, 배포와 운영(배포 순서, 실제 자료 수정, 현장 피드백, 마무리) 규칙 (관리 블록) |
| `.gitignore` | 내 컴퓨터에만 해당하는 값을 담는 `.harness/config.local.json`, `.harness/local/` |
| `.github/workflows/claude-review.yml` | PR마다 도는 [CI 코드 리뷰](../../docs/workflow.md). `ciReview`를 켰을 때만 만들고, 파일 전체를 관리합니다. |

다시 렌더링해도 마커 안쪽만 바뀝니다. 마커 바깥에 직접 쓴 내용은 그대로 남습니다.

## 설정 파일

- 스키마: [`schemas/harness-config.schema.json`](../../schemas/harness-config.schema.json)
- 예시: [협업 모드, Next.js + Supabase + Vercel](../../examples/nextjs-supabase-vercel.config.json), [자율 모드](../../examples/autonomous.config.json)

로컬 경로처럼 내 컴퓨터에만 해당하는 값은 `config.json`에 넣지 않습니다. git에서 제외되는 `.harness/config.local.json`에 둡니다.
