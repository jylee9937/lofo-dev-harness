# 보안 관문 (`security-gate`)

[하네스 소개](../../README.md) · [English](README.en.md)

인증, 권한, 돈, 비밀값, 개인정보, 업로드, webhook을 건드리는 변경을 자동 검사와 독립 검토로 확인합니다. GO가 나오기 전에는 병합하지 않습니다.

Claude가 따르는 전체 절차는 [`SKILL.md`](SKILL.md)에 있습니다(영어).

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
- **체크리스트**: [`skills/security-gate/references/checklist.md`](references/checklist.md)는 항상 출시 전 필수 다섯 가지로 시작합니다.
  1. 서버에서 입력 검증 (SQL 인젝션)
  2. 로그인 시도 제한 (무차별 대입)
  3. 비밀번호 해시
  4. 업로드 형식·크기 제한
  5. 의존성 취약점 점검
- **Codex가 검토할 수 없을 때** (기본값 `security.substitute: allow`): 작성자의 결론을 모르는 Claude 독립 검토자가 대신 보고, 그 GO로 진행합니다. PR에 Codex 대신 Claude가 검토했다고 적고, 한도가 풀리면 같은 지시문으로 Codex가 다시 봅니다. `hold`로 두면 그 GO는 임시이고, 병합은 Codex GO나 사용자의 직접 허락을 기다립니다.
- **검토 후 받아들인 오탐**은 그 파일에 `// security-ok: <규칙> <이유>` 주석을 달아 넘깁니다.
