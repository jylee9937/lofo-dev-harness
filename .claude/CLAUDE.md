# lofo-dev-harness 저장소 규칙

- 새 작업은 이슈부터 만든다. PR 본문 첫 줄에 `Closes #번호`를 적는다(나눠야만 하는 예외는 `Refs #번호`). 이슈 연결이 없는 PR은 훅이 막는다.
- 이슈 하나를 PR 하나로 끝낸다. 이슈가 둘 이상 필요한 큰 일은 에픽 이슈로 묶고 하위 이슈로 연결한다.
- 이슈와 PR은 제목 앞의 종류(`feat:` 등)를 빼고 모두 한국어로 쓴다.
- 이슈 본문은 종류(epic · feat · design · fix · chore)에 맞춰 `templates/ko/issue.md`의 틀로 쓴다.
- PR 본문은 종류(feat · design · fix · chore)에 맞춰 `templates/ko/pr.md`의 틀로 쓴다. 두 틀 모두 안내 주석과 종류 제목(`# feat` 등)은 본문에 넣지 않는다.
- 커밋·푸시·PR·병합은 사용자가 요청할 때만 한다.
- `templates/ko`와 `templates/en`은 항상 함께 고친다.
- README는 소개와 시작하는 법만 짧게 둔다. 기능 설명은 `skills/<이름>/README.md`, `hooks/README.md`, `docs/workflow.md`에 쓰고 영어(`*.en.md`)도 함께 고친다.
- PR 전에 `python3 -m unittest discover -s tests`와 `claude plugin validate . --strict`를 돌린다.
- 공개 저장소다. 개인 경로, 비공개 프로젝트 이름, 내부 정보는 넣지 않는다.
