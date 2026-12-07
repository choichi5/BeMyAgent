# src — 로컬에서 도는 스모크 구현

Python 3.12 표준 라이브러리만 쓴다(말로 입력만 `anthropic` SDK). 설치할 것과 비용이 없다. 쓰는 법은 [../howtouse.md](../howtouse.md)다.

판정 규칙의 본체는 [../reference/engine.py](../reference/engine.py)이고, `service.py`가 그 결과를 두 가지 바꾼다(묶음 이름이 답한 기관이면 재검토 요청, 모르는 기관 이름이면 확신 낮춤).

| 파일 | 내용 |
|---|---|
| `service.py` | 도구 4개, 입력 검증, 기관 이름 구분 |
| `petition.py` | 생활민원 접수 준비·회신 후속 글, 공식 접수 경로 |
| `test_petition.py` | 생활민원·후속·위험·입력 보호 회귀 검사 |
| `render.py` | 카드, 초안, 개인정보 가림 |
| `agent.py` | 말로 입력: 외부 LLM API로 값 뽑기 (`LLM_CHAT=1`일 때만, 요금 있음) |
| `server.py` | 웹 화면 + REST + MCP + `/healthz`, 속도 제한 |
| `web/` | 빌드한 웹 화면 (값을 직접 고르며 AI 없이 같은 판정). 원본은 [../ui/](../ui/), 직접 고치지 않는다 |
| `basis.json` | 조문 원문(2026-12-01 국가법령정보센터 확인), 시행일 |
| `prompt.md` | 에이전트 시스템 프롬프트와 추출 예시 (초안) |
| `eval_cases.json` | 자유 입력 평가 20건 (초안, 사람이 확인 전) |
| `smoke.py` | 서버를 띄워 시나리오를 부르는 점검 |
| `verify.py` | LLM 없이 하는 검증 (규칙표, 기관 이름, 전체 조합, 무작위 입력) |
| `llm_eval.py` | 실제 LLM + MCP 평가 (시나리오, 평가 문장 20건, 지시문 공격 5건) |
| `test_agent.py` | 말로 입력 점검 (가짜 API 서버, 요금 없음) |
| `ui_smoke.py` | 브라우저로 하는 화면+서버 점검, 시연 GIF, 키 없이 써 보기(`--serve`) |
| `baseline.py` | 도구 없는 모델과 비교하는 실험 |
| `PROGRESS.md` | 진행표. 이어서 작업할 때 먼저 읽는다 |

## 실행
`src` 폴더에서 실행한다.

```powershell
python smoke.py
```

```powershell
python server.py
```

서버는 `http://127.0.0.1:8000`에서 열린다. 브라우저로 열면 웹 화면이 나온다. 상태 확인은 `/healthz`, 도구 호출은 `POST /api/route_report` 같은 REST나 `POST /mcp`다.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/route_report -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes('{"facility":"보도도로","address":"경기도 한빛시 새솔동 12","place":"도로","text":"보도블록이 깨졌어요"}'))
```

## 실제 LLM으로 평가
Claude Code CLI를 쓴다(PATH, 환경변수 `CLAUDE_BIN`, 데스크톱 앱에 든 것 순서로 찾는다). 로그인되어 있어야 하고 API 요금 없이 계정 사용량이 든다. 내장 도구는 끄고 이 서버의 도구만 허용한다. 기존 평가 세트는 시설 판정 중심이며 생활민원 도구 검증을 대신하지 않는다.

```powershell
python llm_eval.py --model haiku
```

시나리오 반복(AC-2)은 `--repeat 10`, 일부만 돌릴 때는 `--only S`(시나리오), `E`(평가 문장), `X`(지시문 공격)다.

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
- 브라우저 요청은 로컬 주소에서 온 것만 받는다. `HOST=0.0.0.0`으로 열면 자기 화면에서 온 요청(Origin과 Host가 같음)도 받는다.
- 외부 라이브러리: 없음. 말로 입력을 켤 때만 `requirements-llm.txt`.

## 컨테이너 (배포할 때만)
외부에는 저장소 루트의 `render.yaml`로 Render 무료 웹 서비스에 올린다. 순서는 [사용법](../howtouse.md) 6절이다.

`minwon-pingpong` 폴더에서 `docker build -f src/Dockerfile -t minwon .` 이다. 이 PC에는 Docker가 없어 [CI](../../.github/workflows/ci.yml)가 푸시할 때마다 빌드하고 실행해 점검한다(2026-12-01 통과).
