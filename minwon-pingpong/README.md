# 민원 핑퐁 종결자 (팀 NoSlopPlz)

| 파일 | 내용 |
|---|---|
| [HANDOFF.md](HANDOFF.md) | 처음 보는 AI·팀원용 인수인계 (먼저 읽기) |
| [../understand.md](../understand.md) | 코드 읽는 법 (처음 보는 사람용) |
| [howtouse.md](howtouse.md) | 사용법: 켜기, 웹 화면, MCP, REST, 무료 배포, 문제 해결 |
| [제안서.md](제안서.md) | 공식 양식과 같은 칸의 기획서 원본 |
| [pdf/](pdf/) | 제출용 PDF |
| [시각문서.html](시각문서.html) · [PDF](pdf/시나리오_스토리보드.pdf) | 시나리오·스토리보드 그림 설명서 · [GIF](gif/) (`python build_visual.py`) |
| [../CONTRIBUTING.md](../CONTRIBUTING.md) | 협업 방법: 시작, 브랜치, 점검, 바꿀 때 함께 볼 파일 |
| [src/](src/README.md) | 구현 (서버, 웹 화면, 카드, 프롬프트, 평가) · [진행표](src/PROGRESS.md) |
| [영상_대본.md](영상_대본.md) | 시연 영상 대본·자막·녹화 순서 |
| [specs/spec.md](specs/spec.md) | 무엇을 만드는가 (단일 진실 공급원) |
| [specs/design.md](specs/design.md) | 어떻게 만드는가, 도구 계약, 소관 규칙 |
| [specs/tasks.md](specs/tasks.md) | 일하는 방식·공통 작업 · [A 엔진](specs/tasks-A.md) · [B 에이전트·제품](specs/tasks-B.md) |
| [증빙_설명자료.md](증빙_설명자료.md) | 따로 내는 증빙 자료 초안 |
| [reference/](reference/) | 정답을 계산하는 참조 엔진과 테스트 |

- 전체 점검: `python check.py`
- 기획서 PDF: `python build_form.py` (Edge 필요, markdown-it-py는 있으면 쓴다)
