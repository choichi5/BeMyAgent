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
| Git 소스 | 공개 저장소 `choichi5/BeMyAgent`, `feat/builder-ready` |
| 검수 버전 | `0.1.0`, 고정 커밋 `99c041a304942d40da829b3a81c695670a44fd63` |
| 현재 상태 | MCP 리소스 생성·릴리즈 검수 접수 완료. 운영자 검수 중이며 운영 배포는 아직 |
| 사람 확인 | 검수 승인 뒤 시간당 요금·크레딧 적용·소진 정책 확인. 개인 비용이 생기지 않는 조건에서 배포 |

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
| 릴리즈 커밋 CI | `99c041a`의 전체 검사·MCP 컨테이너 CI 모두 통과 재확인 |
| 같은 파일 묶음의 로컬 실행 | 2026-12-05 통과. Dockerfile의 COPY 목록을 임시 폴더에 복사하고 `python -I -S -B`로 외부 패키지 경로를 끔. `anthropic` 없음 확인 |
| HTTP·MCP | 상태 `chat: false`, 초기화, 도구 목록 3개, 조문 조회, 화면 9개 경로 통과 |
| 네 시나리오 | REST·MCP 재현키 모두 일치. MCP 카드 원문과 REST 카드 일치 |
| 외부 LLM 차단 | `/api/chat`은 `404 LLM_OFF`. SDK 로드·외부 LLM 호출 없음 |
| 빌더 리소스·릴리즈 | 사용자 직접 진행 뒤 `0.1.0` 검수 접수 확인. 생성일 `2026-12-05 10:33:25`(KST), 상태 ‘검수중’ |
| 빌더 취약점 검사 | `2026-12-05 10:34:04`(KST), ‘통과 Critical 0건 · High 54건’. Critical 0 기준 통과이며 운영자 승인과 별개 |
| 빌더 운영 상태 | 배포하기 비활성, 처음 운영 `-`, 제공 도구 없음. Agent의 배포된 MCP 목록에도 없음 |
| 빌더 배포·연결·모델 실행 | 미실시. 검수 접수와 로컬 검사는 운영 실행 성공의 증거가 아님 |

## 빌더 진행 이력과 다음 단계

| 단계 | 확인한 것 |
|---|---|
| 초기 준비 | Git URL `https://github.com/choichi5/BeMyAgent.git`, 당시 ref `codex/builder-ready`, `Dockerfile.mcp`, 포트 8000 입력. PAT·시크릿 없음. 자동 승인 검토가 생성 클릭을 차단해 사람에게 인계 |
| 검사 이력 | 판정 서버 소스 `bdd3987`, CI 검증 커밋 `cadc4a8`. 기존 로컬 화면·영상 수정본은 이 준비 브랜치에 포함하지 않음 |
| 브랜치 변경 | 12/5 사용자 요청으로 `feat/builder-ready`로 변경. 이전 이름이 보이는 사진은 당시 기록으로 보존 |
| MCP 생성 | 사용자가 ‘민원 핑퐁 판정 도구’(`minwon-rules`) 생성. 현재 ref·Dockerfile·포트 확인. 코드 판정과 다음 행동, 필요할 때 이송·재검토·조정 요청을 설명에 반영 |
| 릴리즈 준비 | `0.1.0`, 1 vCPU·2 GB·컨테이너 1개. 자동 승인 검토가 릴리즈 생성 클릭을 거절한 뒤 사용자가 직접 진행 |
| 검수 접수 | 현재 ‘검수중’. Streamable HTTP·`/mcp`·포트 8000 확인. [사진 7](evidence/2026-12-05/07-mcp-review-pending.jpg) |
| 취약점 후속 확인 | High 54건의 패키지 버전·수정 가능 여부 확인 필요. [사진 8](evidence/2026-12-05/08-mcp-security-scan.jpg). 검사 통과 뒤에도 릴리즈는 검수 중이며 배포하기는 비활성 |
| 다음 | 추가 생성 없이 운영자 검수 결과 대기. 승인 뒤 배포 버튼 활성화·비용 조건을 확인하고 사람이 배포 |
| 비용 미확인 | 배포 후 시간 기준 자원 사용료 안내는 확인. 구체 시간당 요금·크레딧 적용·소진 정책은 아직 확인 전 |

배포 후에는 Agent에 세 도구를 연결하고 공개 HTTPS에서 초기화·도구 목록·네 시나리오를 확인한다. 빌더의 실제 모델 실행과 카드 원문 대조는 그다음이다. 가입·배포·제출은 사람이 한다.

High 항목은 실제 이미지의 패키지 버전과 취약 기능 사용 여부를 대조해 조치한다. 확인 자료: Debian의 [ncurses](https://security-tracker.debian.org/tracker/CVE-2025-69720), [OpenSSL](https://security-tracker.debian.org/tracker/CVE-2026-107494), [SQLite](https://security-tracker.debian.org/tracker/CVE-2026-119373) 기록. 화면에는 설치 버전·수정 버전이 없어 전체 영향과 해결 여부를 단정하지 않는다. 현재 검수 릴리즈의 코드·베이스 이미지는 바꾸지 않았다.
