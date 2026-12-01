# understand.md — 이 저장소 읽는 법

> [Understand Anything](https://github.com/Egonex-AI/Understand-Anything)의 `understand-onboard` 안내서 칸 구성(개요 → 층 → 핵심 개념 → 따라가기 → 파일 지도 → 조심할 곳)을 따랐다.
> 자동 분석(지식 그래프, 대시보드)은 돌리지 않았고, 코드를 직접 읽고 썼다. 줄 번호는 2026-12-01 기준이다.

## 1. 프로젝트 개요

| 항목 | 내용 |
|---|---|
| 이름 | 민원 핑퐁 종결자 (팀 NoSlopPlz) |
| 한 줄 | "저희 소관이 아닙니다"라는 답이 법령의 관리 기준과 맞는지 보고, 다음에 보낼 글을 만든다 |
| 목적 | 「2026 비 마이 에이전트」 공모전 출품작. 운영 서비스가 아니다 |
| 언어 | 판정 서버 Python 3.12(표준 라이브러리), 화면 JavaScript(React) |
| 바깥 의존 | 화면 빌드(React, Meta Astryx, Vite), 말로 입력(`anthropic` SDK, 켠 경우만) |
| 시작점 | [src/server.py](minwon-pingpong/src/server.py) (서버), [ui/src/App.jsx](minwon-pingpong/ui/src/App.jsx) (화면) |
| 실행 | `minwon-pingpong` 폴더에서 `python src/server.py` → http://127.0.0.1:8000 |

## 2. 3분 안에 이해하기

시청의 답은 **글자까지 같고** 주소의 면/동만 다른데, 다음 행동이 갈린다.

| 주소 | 시청의 답 | 기준표 | 다음 행동 | 재현키 |
|---|---|---|---|---|
| 한빛시 **솔내면** 34 | "지방도라 우리 소관이 아니다" | 시의 면 지역 지방도는 도지사 | 시청 말이 맞다 → 시청에 **이송 요청** | `afcefa5f` |
| 한빛시 **새솔동** 12 | 같은 답 | 시의 동 지역 지방도는 시장 | 기준과 어긋난다 → 시청에 **재검토 요청** | `1260e7a7` |

| 일 | 누가 |
|---|---|
| 말과 회신에서 사실 뽑기 (시설, 주소, 도로 종류, 근거 문장…) | LLM, 또는 사람이 화면에서 직접 고름 |
| 소관·확신·다음 행동·초안 | **코드 규칙만** |
| 제출 | 주민 |

LLM이 판정하지 않으므로 같은 사실이면 같은 결과와 같은 재현키가 나온다. 한빛시는 가상의 도시다.

## 3. 층

```mermaid
flowchart TB
    subgraph UI["④ 화면 · ui/src → 빌드 → src/web"]
        APP[App.jsx] --> PARTS[parts.jsx]
        PARTS --> CARD[ResultCard.jsx]
        PARTS --> DESK[desk.js]
        DESK --> DATA[data.js]
    end
    subgraph SV["③ 서버와 연결"]
        SERVER[server.py]
        AGENT[agent.py]
    end
    subgraph TOOL["② 도구"]
        SERVICE[service.py]
        RENDER[render.py]
        BASIS[(basis.json)]
    end
    subgraph RULE["① 규칙"]
        ENGINE[engine.py]
    end
    DESK -- "/api/..." --> SERVER
    MCP["MCP 클라이언트 · 빌더"] -- "/mcp" --> SERVER
    SERVER --> AGENT
    SERVER --> SERVICE
    AGENT --> SERVICE
    SERVICE --> ENGINE
    SERVICE --> RENDER
    RENDER --> ENGINE
    RENDER --> BASIS
```

| 층 | 맡는 일 | 지켜야 할 것 |
|---|---|---|
| ① 규칙 | 주소 → 지역 유형 → 관리 기관 → 다음 행동 → 재현키 | 순수 함수. 시계·난수·네트워크 없음 |
| ② 도구 | 입력 검증, 기관 이름 통일, 카드와 초안, 개인정보 가림 | 모르는 값은 `모름`. 근거 문장은 원문 그대로 |
| ③ 서버·연결 | 웹 화면, REST, MCP, 상태 확인, 말로 입력 | 입력을 저장하지 않음. 표준 라이브러리만(`agent.py` 제외) |
| ④ 화면 | 입력 칸, 예시, 결과 카드 | 판정하지 않음. 서버 카드를 그대로 그림 |
| ⑤ 점검 | 재현키, 전체 조합, 브라우저, 실제 LLM | 재현키를 맞추려고 규칙을 바꾸지 않음 |
| ⑥ 문서·제출물 | spec, 설계, 기획서, 영상 대본, 증빙 | `specs/spec.md`가 기준 |

## 4. 핵심 개념

| 낱말 | 뜻 |
|---|---|
| 지역 유형 | 주소 문자열에서 코드가 정한다: `시_동`, `시_읍면`, `군`, `특광역시_동`, `특광역시_읍면`, `특별자치`, `모름` |
| 확신 | `확정` / `유력` / `확인 필요` (`긴급`은 보류한 기능) |
| `facts` | 주민이 말한 사실 |
| `reply` | 기관의 답: 원문, 근거 문장(`quote`), 답한 기관, 결론, 이송 여부, 접수 경로 |
| `claimed` | 답이 직접 말한 사실. 이 값을 덮어 소관을 **다시** 계산한다 |
| `history` | 앞선 답들. 서버가 상태를 저장하지 않아 매번 함께 보낸다 |
| `QUOTE_NOT_FOUND` | 근거 문장이 회신 원문에 글자 그대로 없으면 거절 (LLM이 지어낸 말 차단) |
| `display_markdown` | 서버가 만든 카드. 모델과 화면은 고치지 않고 보여 준다 |
| 재현키 | 기준표 버전 + 판정 결과의 SHA-256 앞 8자리 |
| 결론이 바뀌는 조건 | 도로 시설에서 주소나 도로 종류가 달랐다면. 카드에만 보이고 재현키에는 없다 |

## 5. 따라가기: `면 지역` 버튼을 누르면

| 순서 | 어디 | 하는 일 |
|---|---|---|
| 1 | [data.js](minwon-pingpong/ui/src/data.js#L31) `DEMOS` | 예시의 `facts`와 `reply` |
| 2 | [desk.js](minwon-pingpong/ui/src/desk.js#L90) `runDemo` | 입력 칸을 채우고 `judge_reply`를 부른다 |
| 3 | [server.py](minwon-pingpong/src/server.py#L162) `do_POST` | 크기·출처·호출 횟수를 확인하고 도구로 넘긴다 |
| 4 | [service.py](minwon-pingpong/src/service.py#L178) `judge_reply` | 입력 검증, "시청" 같은 이름을 규칙 이름으로 ([`agency`](minwon-pingpong/src/service.py#L43)) |
| 5 | [engine.py](minwon-pingpong/reference/engine.py#L23) `region_of` | "솔내면" → `시_읍면` |
| 6 | [engine.py](minwon-pingpong/reference/engine.py#L129) `judge_reply` | 답이 말한 "지방도"를 덮어 다시 계산 → 도지사 → `이송요청` |
| 7 | [service.py](minwon-pingpong/src/service.py#L212) `_judge` | 보정 두 가지 (6절 아래 표) |
| 8 | [render.py](minwon-pingpong/src/render.py#L144) `reply_card` | 카드와 초안, 개인정보 가림 |
| 9 | [ResultCard.jsx](minwon-pingpong/ui/src/ResultCard.jsx#L20) `parseCard` | 카드의 줄 머리를 읽어 화면 칸으로 |

같은 길을 터미널에서:

```powershell
python src/smoke.py
```

## 6. 파일 지도

모두 `minwon-pingpong/` 아래다.

| 층 | 파일 | 하는 일 |
|---|---|---|
| ① | [reference/engine.py](minwon-pingpong/reference/engine.py) | 판정 규칙의 본체 |
| ① | [reference/golden.json](minwon-pingpong/reference/golden.json) · [test_engine.py](minwon-pingpong/reference/test_engine.py) | 정답값과 점검 |
| ② | [src/service.py](minwon-pingpong/src/service.py) | 도구 3개: `route_report`, `judge_reply`, `get_basis` |
| ② | [src/render.py](minwon-pingpong/src/render.py) | 카드 문구, 초안, 가림, 조사 붙이기 |
| ② | [src/basis.json](minwon-pingpong/src/basis.json) | 조문 원문, 시행일, 원문 주소 |
| ③ | [src/server.py](minwon-pingpong/src/server.py) | 웹·REST·MCP·`/healthz`, 도구 입력 설명(스키마) |
| ③ | [src/agent.py](minwon-pingpong/src/agent.py) · [prompt.md](minwon-pingpong/src/prompt.md) | 말로 입력: LLM이 도구 입력 값만 뽑는다 |
| ④ | [ui/src/App.jsx](minwon-pingpong/ui/src/App.jsx) | 배치: 넓으면 좌우, 좁으면 위아래, 비교는 결과만 |
| ④ | [ui/src/parts.jsx](minwon-pingpong/ui/src/parts.jsx) | 예시 버튼, 입력 칸, 결과 자리 |
| ④ | [ui/src/desk.js](minwon-pingpong/ui/src/desk.js) | 화면 상태와 서버 호출 |
| ④ | [ui/src/ResultCard.jsx](minwon-pingpong/ui/src/ResultCard.jsx) | 결과 카드 |
| ④ | [ui/src/data.js](minwon-pingpong/ui/src/data.js) · [main.jsx](minwon-pingpong/ui/src/main.jsx) | 선택지와 예시 · 테마, 글꼴, 한국어 |
| ④ | `src/web/` | 빌드 결과. **직접 고치지 않는다** |
| ⑤ | [check.py](minwon-pingpong/check.py) | 아래 점검을 한 번에 |
| ⑤ | [src/smoke.py](minwon-pingpong/src/smoke.py) · [verify.py](minwon-pingpong/src/verify.py) | 서버 점검 · 규칙표와 대량 조합 |
| ⑤ | [src/test_agent.py](minwon-pingpong/src/test_agent.py) | 말로 입력 (가짜 API, 요금 없음) |
| ⑤ | [src/ui_smoke.py](minwon-pingpong/src/ui_smoke.py) | 브라우저 점검, 시연 GIF |
| ⑤ | [src/llm_eval.py](minwon-pingpong/src/llm_eval.py) · [eval_cases.json](minwon-pingpong/src/eval_cases.json) · [baseline.py](minwon-pingpong/src/baseline.py) | 실제 LLM 평가 · 도구 없는 모델과 비교 |
| ⑥ | [specs/](minwon-pingpong/specs) · [제안서.md](minwon-pingpong/제안서.md) · [HANDOFF.md](minwon-pingpong/HANDOFF.md) · [src/PROGRESS.md](minwon-pingpong/src/PROGRESS.md) | 요구사항 · 기획서 · 인수인계 · 진행 기록 |

## 7. 조심할 곳

| 곳 | 왜 | 함께 볼 것 |
|---|---|---|
| `engine.py`의 `ROAD`, `UNKNOWN` | 법령을 옮긴 표다. 바꾸면 재현키가 바뀐다 | spec → 엔진 → golden → 제안서 → 영상 대본 |
| `service.py`가 엔진 결과를 바꾸는 두 곳 | 판정이 엔진에만 있지 않다: ① 시장·군수·구청장 묶음 이름이 답한 기관이면 재검토 요청 ② 모르는 기관 이름이면 확신 한 단계 낮춤 | 규칙을 옮길 때 `engine.py`, `service.py`, `render.py`, `basis.json`을 함께 |
| `service.agency` | 기관 이름 통일. 잘못 바꾸면 글이 다른 기관에 간다 | `verify.py`의 이름 점검, design §2.1 |
| `render.py` ↔ `ResultCard.jsx` | 화면이 카드의 줄 머리(`##`, `**…**`, `- `, `> `, `⚠️ `)를 읽는다 | 둘을 함께 고치고 `ui_smoke.py` |
| `server.py`의 도구 스키마 | LLM이 읽는 설명이다 | `prompt.md`, `service.py` 검증, design §2 |
| `desk.js`의 요청 처리 | 지운 뒤에 온 응답을 버리고, 겹친 요청을 막는다 | `ui_smoke.py` |
| `llm_eval.py` | 제안서 5절의 입력 문장을 읽는다 | 제안서 형식을 바꾸면 함께 |

## 8. 하고 싶은 것별 시작점

| 하고 싶은 것 | 열 파일 | 고친 뒤 |
|---|---|---|
| 결과가 왜 이렇게 나오는지 | `reference/engine.py` | `python reference/test_engine.py` |
| 카드 말 바꾸기 | `src/render.py` | `python check.py` |
| 화면 바꾸기 | `ui/src/` | `ui`에서 `npm run build`, `python src/ui_smoke.py --no-llm` |
| 시설·도로 선택지 바꾸기 | `src/service.py`, `ui/src/data.js` | `python check.py` |
| 말로 입력의 뽑기 품질 | `src/prompt.md` | `python src/llm_eval.py` (계정 사용량) |
| 배포 | [howtouse.md](minwon-pingpong/howtouse.md) 6절 | `/healthz` 확인 |

더 읽기: [README](README.md) → [HANDOFF](minwon-pingpong/HANDOFF.md) → [spec](minwon-pingpong/specs/spec.md) → [design](minwon-pingpong/specs/design.md)
