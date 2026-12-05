# MCP 빌드 준비

| 설정 | 값 |
|---|---|
| 용도 | 빌더가 부를 코드 판정 서버. 모델은 빌더에서 사용 |
| 빌드 기준 폴더 | 저장소 루트 `.` |
| Dockerfile | 루트의 `Dockerfile.mcp` |
| 실행 | Python 3.12, 표준 라이브러리, `nobody` 사용자 |
| 포트·접속 | `HOST=0.0.0.0`, `PORT=8000` |
| 도구 주소 | 배포 주소 뒤 `/mcp`, Streamable HTTP |
| 상태 주소 | 배포 주소 뒤 `/healthz` |
| 말로 입력 | `LLM_CHAT=0`. 외부 LLM SDK·API 키 불필요 |
| 배포 버전 | 검토한 파일을 포함해 공개된 Git 커밋으로 고정. 로컬 수정본은 배포 버전이 아님 |
| 사람 확인 | 빌드 기준 폴더·파일 지정, 비용·크레딧 조건, 검수 경로를 확인한 뒤 배포 |

[`Dockerfile.mcp`](../../Dockerfile.mcp)는 서버·판정·카드·근거·프롬프트·기존 화면만 복사한다. `agent.py`는 서버가 읽으므로 포함하지만, SDK는 말로 입력을 호출할 때만 가져온다. 기존 Render용 [`src/Dockerfile`](../src/Dockerfile)은 그대로 둔다.

## 로컬 컨테이너 확인

Docker가 있는 PC에서 저장소 루트를 기준으로 실행한다. 외부 API 키는 넣지 않는다.

```powershell
docker build -f Dockerfile.mcp -t minwon-mcp .
docker run --rm --name minwon-mcp -p 127.0.0.1:8000:8000 minwon-mcp
```

다른 터미널에서 상태와 도구를 확인한다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/healthz
Invoke-RestMethod http://127.0.0.1:8000/mcp -Method Post -ContentType 'application/json' -Body '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
```

| 확인 | 기대 |
|---|---|
| 상태 | `ok: true`, `chat: false` |
| 도구 | `route_report`, `judge_reply`, `get_basis` |
| 시나리오 | `a9a0e55a`, `afcefa5f`, `1260e7a7`, `7575cbbd` 유지 |
| 원문 | 코드가 만든 `display_markdown`과 빌더 표시를 별도로 대조 |

## 이번 검증 범위

| 항목 | 상태 |
|---|---|
| 실제 Docker 빌드·실행 | GitHub CI의 `cadc4a8`에서 통과. 이 PC에는 Docker CLI가 없어 CI에서 실행. [검사 기록](https://github.com/choichi5/BeMyAgent/actions/runs/47459535819) |
| 같은 파일 묶음의 로컬 실행 | 2026-12-05 통과. Dockerfile의 COPY 목록을 임시 폴더에 복사하고 `python -I -S -B`로 외부 패키지 경로를 끔. `anthropic` 없음 확인 |
| HTTP·MCP | 상태 `chat: false`, 초기화, 도구 목록 3개, 조문 조회, 화면 9개 경로 통과 |
| 네 시나리오 | REST·MCP 재현키 모두 일치. MCP 카드 원문과 REST 카드 일치 |
| 외부 LLM 차단 | `/api/chat`은 `404 LLM_OFF`. SDK 로드·외부 LLM 호출 없음 |
| 빌더 배포·연결·모델 실행 | 미실시. 로컬 실행은 빌더 실행 성공의 증거가 아님 |

빌더 생성 폼에는 Git URL `https://github.com/choichi5/BeMyAgent.git`, ref `codex/builder-ready`, Dockerfile `Dockerfile.mcp`, 포트 `8000`을 입력했다. PAT·시크릿은 비웠다. 생성이 배포·비용으로 이어질 가능성 때문에 자동 승인 검토가 생성 클릭을 차단했다. 폼은 사람이 검토하고 이어서 조작한다. 확인한 판정 서버 소스는 `bdd3987`, CI 수정까지 포함한 검증 커밋은 `cadc4a8`이다. 이 준비 브랜치에는 기존 로컬 화면·영상 수정본을 포함하지 않았다.

2026-12-05 사용자 요청으로 GitHub와 로컬 브랜치를 `feat/builder-ready`로 바꿨다. 생성할 때 폼의 **브랜치/ref를 `feat/builder-ready`로 수정**한다. 사진은 변경 전 기록이므로 원본을 보존한다.

배포 후에는 공개 HTTPS에서 초기화·세 도구·네 시나리오를 다시 확인한다. 가입·배포·제출은 사람이 한다.
