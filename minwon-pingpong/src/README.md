# src — 로컬에서 도는 스모크 구현

Python 3.12 표준 라이브러리만 쓴다. 설치할 것과 비용이 없다. 판정 규칙은 [../reference/engine.py](../reference/engine.py)를 그대로 불러 쓴다.

| 파일 | 내용 |
|---|---|
| `service.py` | 도구 3개, 입력 검증, 기관 이름 통일 |
| `render.py` | 카드, 초안, 개인정보 가림 |
| `server.py` | REST + MCP + `/healthz`, 속도 제한 |
| `basis.json` | 조문 원문(2026-12-01 국가법령정보센터 확인), 시행일 |
| `prompt.md` | 에이전트 시스템 프롬프트와 추출 예시 (초안) |
| `eval_cases.json` | 자유 입력 평가 20건 (초안, 사람이 확인 전) |
| `smoke.py` | 서버를 띄워 시나리오를 부르는 점검 |
| `verify.py` | LLM 없이 하는 검증 (규칙표, 기관 이름, 전체 조합, 무작위 입력) |
| `PROGRESS.md` | 진행표. 이어서 작업할 때 먼저 읽는다 |

## 실행
`src` 폴더에서 실행한다.

```powershell
python smoke.py
```

```powershell
python server.py
```

서버는 `http://127.0.0.1:8000`에서 열린다. 상태 확인은 `/healthz`, 도구 호출은 `POST /api/route_report` 같은 REST나 `POST /mcp`다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/route_report -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes('{"facility":"보도도로","address":"경기도 한빛시 새솔동 12","place":"도로","text":"보도블록이 깨졌어요"}'))
```

## 에이전트로 써 보기 (선택)
서버를 켠 채 Claude Code 같은 MCP 클라이언트에 연결하면 말로 시험할 수 있다. 추가 서버 비용은 없고, 클라이언트의 모델 사용량만 든다. 아래 명령은 그 클라이언트 설정을 바꾼다.

```powershell
claude mcp add --transport http minwon http://127.0.0.1:8000/mcp
```

연결한 뒤 `prompt.md`의 본문을 지시로 붙여 넣는다.

## 운영 메모
- 환경변수 `HOST`(기본 `127.0.0.1`), `PORT`(기본 `8000`). 외부에 열 때만 `HOST=0.0.0.0`.
- 상태를 저장하지 않는다. 죽으면 다시 켜면 된다.
- 로그에는 도구 이름, 재현키(또는 오류 코드), 걸린 시간만 남는다.
- 요청 본문 256KB, 접속 주소당 분당 120회, 연결 10초 제한.
- 로그인(인증)이 없다. 공개 배포 전에 속도 제한 기준과 공개 범위를 다시 정한다.
- 외부 라이브러리: 없음.

## 컨테이너 (배포할 때만)
`minwon-pingpong` 폴더에서 `docker build -f src/Dockerfile -t minwon .` 이다. 아직 빌드해 보지 않았다.
