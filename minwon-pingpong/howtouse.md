# 사용법 — 민원 핑퐁 종결자

"저희 소관이 아닙니다"라는 답을 받았을 때, 그 답이 법령의 관리 기준과 맞는지 보고 다음에 보낼 글을 만든다.

- 접수를 대신 하지 않는다. 만든 글은 직접 확인하고 국민신문고 등에 제출한다.
- 결과는 관리 기관 **후보** 안내다. 법적 책임 판단이 아니다.
- 이름·전화번호·주민번호는 넣지 않는다.
- 위험한 상황이면 이 도구를 쓰기 전에 119(화재·구조)나 112(경찰)에 먼저 신고한다.

## 1. 켜기

Python 3.12만 있으면 된다. 설치할 패키지와 비용이 없다(말로 입력만 예외, 5절). 아래 명령은 `minwon-pingpong` 폴더에서 실행한다.

```powershell
python src/server.py
```

브라우저에서 http://127.0.0.1:8000 을 연다. 끄려면 터미널에서 `Ctrl+C`.

## 2. 웹 화면

AI 없이 값을 직접 고른다. 판정 규칙은 AI 에이전트가 쓰는 것과 같다. 말로 입력을 켰으면(5절) 화면 위에 입력 칸이 하나 더 나온다. 밝은 화면과 어두운 화면은 기기 설정을 따른다.

### 시연 버튼
버튼을 누르면 입력이 채워지고 바로 결과가 나온다. 한빛시는 가상의 도시다.

| 버튼 | 상황 | 결과 | 재현키 |
|---|---|---|---|
| 첫 신고 | 동 지역의 깨진 보도 | 신고할 곳 | `a9a0e55a` |
| 면 지역 | "지방도라 우리 소관이 아니다" + 면 주소 | 이송 요청 | `afcefa5f` |
| 동 지역 | 같은 답 + 동 주소 | 재검토 요청 | `1260e7a7` |
| 핑퐁 | 경찰서가 넘기고 시청이 되돌림 | 조정 요청 | `7575cbbd` |
| 면·동 비교 | 답은 같고 주소만 다름 | 두 카드를 나란히 | |

### 처음 신고할 때 (`신고`)
1. 시설을 고른다.
2. 주소를 **동·읍·면까지** 적는다. 도로명만 적으면 지역을 알 수 없어 되묻는다. 시·도부터 적는다.
3. 위치(도로, 단지 안, 개인 땅, 공공장소)를 고른다. 모르면 `모름`.
4. 도로 종류는 **확실히 아는 경우에만** 고른다.
5. 상황을 적고 `확인`.

### 답을 받았을 때 (`답변 확인`)
1. 위의 시설·주소를 채운다.
2. 답변 원문을 그대로 붙여 넣고 근거 문장을 고른다.
3. 답변 기관, 지목 기관, 답변 뜻, 접수 경로, 이송 여부를 고른다.
4. `답변 속 도로`·`답변 속 위치`는 답이 **직접 말한** 것만 고른다. 짐작한 것은 `언급 없음`.
5. `확인`.

여러 번 주고받았으면 오래된 답부터 입력하고 `기록에 추가`를 누른다. 마지막 답은 추가하지 않고 `확인`을 누른다. 잘못 담은 것은 `삭제`.

### 결과 카드 읽기
위에서부터 **다음 행동 → 보낼 곳·확신 → 이유 → 근거 조문 → 왕복 기록 → 복사할 글 → 결론이 바뀌는 조건 → 주의 → 재현키**다. `글 복사`로 글을 복사하고, `조문 원문`으로 조문 문구와 원문 주소를 본다.

| 다음 행동 | 뜻 |
|---|---|
| 신고할 곳 | 처음 신고할 기관과 글 |
| 추가 확인 | 정보가 모자라다. 묻는 것에 답해 다시 확인한다 |
| 처리 대기 | 처리하겠다는 답이다. 새로 보낼 글이 없다 |
| 보완 제출 | 요청한 자료를 채워 같은 기관에 보낸다 |
| 재검토 요청 | 답한 기관이 관리 기관 후보로 보인다 |
| 이송 요청 | 새로 쓰지 말고, 답한 기관에 소관 기관으로 넘겨 달라고 한다 |
| 이송 확인 | 이송받은 기관에 접수됐는지 확인한다 |
| 서면 접수 | 전화로 들은 답은 기록이 남지 않으니 서면으로 낸다 |
| 조정 요청 | 기관끼리 미루면 국민권익위원회에 조정을 요청한다 |

| 확신 | 뜻 |
|---|---|
| 확정 | 입력한 사실이 맞다면 조문이 한 기관을 가리킨다 |
| 유력 | 가장 그럴듯한 후보다. 예외가 있을 수 있다 |
| 확인 필요 | 후보가 갈리거나 정보가 모자라다. 단정하지 않는다 |

**결론이 바뀌는 조건**은 도로 시설에만 나온다. 주소(동↔읍·면)나 도로 종류가 달랐다면 결론이 무엇이 되는지 보여 준다.

**재현키**는 같은 판정이면 항상 같은 8자리 값이다. 값이 다르면 입력한 사실 중 어딘가가 다르다.

## 3. AI 에이전트로 쓰기 (MCP)

서버를 켠 채 Claude Code 같은 MCP 클라이언트에 연결하면 말로 쓸 수 있다. 서버 비용은 없고 클라이언트의 모델 사용량만 든다. 아래 명령은 그 클라이언트의 설정을 바꾼다.

```powershell
claude mcp add --transport http minwon http://127.0.0.1:8000/mcp
```

[src/prompt.md](src/prompt.md)의 본문을 지시로 붙여 넣은 뒤, 상황을 말하면 된다.

> 경기도 한빛시 솔내면 34 앞 도로 보도블록이 깨졌어요. 시청에 신고했더니 "해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다."라고 왔어요.

연결을 지우려면:

```powershell
claude mcp remove minwon
```

## 4. REST로 부르기

| 주소 | 하는 일 |
|---|---|
| `POST /api/route_report` | 처음 신고 |
| `POST /api/judge_reply` | 받은 답 판정 |
| `POST /api/get_basis` | 근거 조문 보기 |
| `POST /api/chat` | 말로 입력 (켠 경우에만, 5절) |
| `POST /mcp` | MCP (JSON-RPC) |
| `GET /healthz` | 상태 확인 |

PowerShell 예시:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/route_report -Method Post -ContentType 'application/json; charset=utf-8' -Body ([Text.Encoding]::UTF8.GetBytes('{"facility":"보도도로","address":"경기도 한빛시 새솔동 12","place":"도로","text":"보도블록이 깨졌어요"}'))
```

받을 수 있는 항목과 값은 [specs/design.md](specs/design.md) 2절에 있다.

## 5. 말로 입력 (외부 LLM API, 요금 있음)

외부 LLM API(Anthropic Claude)가 주민의 말에서 **값만 뽑는다.** 판정과 카드는 지금까지와 같은 코드 규칙이 만들고, 모델은 카드를 옮겨 적지 않는다. 그래서 카드가 중간에 바뀌지 않는다.

### API 키 없이 이 PC에서 써 보기
Claude Code(데스크톱 앱 또는 CLI)에 로그인돼 있으면 키 없이 같은 화면을 쓸 수 있다. API 요금은 없고 **계정 사용량**이 든다. 이 PC에서만 열린다.

```powershell
python src/ui_smoke.py --serve
```

### API 키로 켜기
키는 [Claude Console](https://platform.claude.com)에서 직접 만든다. **키를 파일, 문서, 채팅, 영상에 남기지 않는다.**

1. Console에서 **지출 한도를 먼저 정한다.** 이것이 진짜 요금 상한이다.
2. 패키지를 설치한다.

```powershell
pip install -r src/requirements-llm.txt
```

3. 키를 이 터미널에만 넣는다. 화면에 보이지 않게 입력받는다.

```powershell
$env:ANTHROPIC_API_KEY = [Net.NetworkCredential]::new('', (Read-Host 'API 키' -AsSecureString)).Password
```

4. 켜고 http://127.0.0.1:8000 을 연다. 맨 위에 "말로 입력" 칸이 보이면 된다.

```powershell
$env:LLM_CHAT = '1'; python src/server.py
```

| 환경변수 | 기본값 | 뜻 |
|---|---|---|
| `LLM_CHAT` | 꺼짐 | `1`일 때만 켜진다. 끄면 키가 있어도 부르지 않는다 |
| `ANTHROPIC_API_KEY` | 없음 | SDK가 읽는다 |
| `LLM_MODEL` | `claude-haiku-5-5` | 쓸 모델. 가장 싼 것이 기본이다. 바꾸려면 `claude-sonnet-5-5`나 `claude-opus-5-5` |
| `LLM_DAILY` | `50` | 하루에 API를 부르는 횟수. 서버를 다시 켜면 0부터 센다 |

### 요금 (100만 토큰당 달러, 2026-11-03 기준. 쓰기 전에 공식 가격을 다시 본다)

| 모델 | 입력 | 출력 |
|---|---|---|
| `claude-opus-5-5` | 4 | 20 |
| `claude-sonnet-5-5` | 2 | 10 |
| `claude-haiku-5-5` | 0.1 | 0.5 |

도구가 값을 거절하면 최대 3번 부른다. 실제 요금은 키로 한 번도 재지 않았다.

### 알아 둘 것
- 적은 말은 Anthropic으로 간다. 전화번호·주민번호·담당자 이름 꼴은 보내기 전에 가리지만 전부 잡지는 못한다.
- 로그인이 없다. 외부 주소에서 켜면 누구나 키 주인의 요금을 쓸 수 있다. `LLM_DAILY`와 Console 지출 한도를 낮게 둔다.
- `LLM_MODEL`을 Opus나 Sonnet으로 바꾸면 거절된 요청을 API가 다른 Claude 모델로 다시 답할 수 있다(`fallbacks`). Haiku는 해당 없다.
- AI가 멈추면 값을 직접 고르는 화면은 그대로 쓸 수 있다.
- **공모전 제출에 쓰는 법은 12/4에 정한다.** 최종본은 빌더에 배포해야 하고, 빌더가 외부 키를 받는지는 아직 모른다. 쓴 모델은 기획서와 증빙에 적어야 한다.

### 확인
키와 요금 없이 연결 코드를 점검한다(가짜 API 서버).

```powershell
python src/test_agent.py
```

실제 API로 평가한다(**요금이 든다**).

```powershell
python src/llm_eval.py --api --model claude-haiku-5-5
```

## 6. 외부 주소에 올리기 (비용 0원)

말로 입력을 끈 상태의 순서다. 켜려면 Render의 환경변수 화면에 5절의 값을 직접 넣는다.


Render 무료 웹 서비스를 쓴다. 가입과 배포는 사람이 직접 한다.

**결제 수단을 등록하지 않는다.** 카드를 요구하면 넣지 말고 멈춘다.

1. render.com에 가입한다.
2. `New` → `Web Service`에서 GitHub 저장소를 고른다.
3. 아래처럼 정한다. (`New` → `Blueprint`로 저장소 루트의 `render.yaml`을 읽혀도 같다.)

| 항목 | 값 |
|---|---|
| Language | `Docker` |
| Branch | `smoke-impl` (합쳤으면 `main`) |
| Root Directory | `minwon-pingpong` |
| Dockerfile Path | `./src/Dockerfile` |
| 요금제 | **Free** (기본 선택이 유료일 수 있으니 확인) |
| Health Check Path | `/healthz` |

4. 배포가 끝나면 `https://<서비스 이름>.onrender.com/healthz`를 열어 `"ok": true`를 확인한다.
5. 같은 주소의 첫 화면에서 시연 버튼 4개의 재현키가 위 표와 같은지 본다.
6. 빌더에는 `https://<서비스 이름>.onrender.com/mcp`를 연결한다.
7. 기능 동결 뒤에는 서비스 설정에서 Auto-Deploy를 끈다.

주의: 15분 동안 요청이 없으면 잠들고, 깨는 데 약 1분이 걸린다. 시연이나 녹화 전에 `/healthz`를 먼저 연다. 조건 전체는 [specs/design.md](specs/design.md) 7절.

## 7. 점검

한 번에 모두:

```powershell
python check.py
```

화면과 서버를 진짜 브라우저로 점검한다(`pip install playwright pillow`, PC의 Edge 사용).

```powershell
python src/ui_smoke.py --no-llm
```

말로 입력까지 실제 Haiku로 확인하고 [시연 GIF](gif/8_실제화면_시연.gif)를 다시 만든다(계정 사용량이 든다).

```powershell
python src/ui_smoke.py
```

실제 AI 모델 평가(로그인한 계정의 사용량이 든다):

```powershell
python src/llm_eval.py --model haiku
```

### 화면을 고칠 때만
화면은 [ui/](ui/)의 React 코드(Meta [Astryx](https://github.com/meta/astryx) 디자인 시스템, Pretendard 글꼴)를 빌드한 `src/web/`이다. 빌드 결과가 저장소에 있으므로 **실행만 할 때는 Node가 필요 없다.** 고쳤으면 `ui` 폴더에서(Node 22.13 이상) 아래를 실행하고 서버를 다시 켠 뒤 `src/web`도 커밋한다.

```powershell
npm ci --ignore-scripts
```

```powershell
npm run build
```

## 8. 문제가 생기면

| 증상 | 해결 |
|---|---|
| 포트를 이미 쓰고 있다 | `$env:PORT=8001; python src/server.py` |
| "지역 유형을 알 수 없는 곳" | 주소에 시·도와 동·읍·면을 넣는다 |
| 결과가 "확인 필요"만 나온다 | 카드의 질문(도로 종류, 자리, 표찰)에 답한다. 특별자치시·도는 현재 모두 확인 필요다 |
| `QUOTE_NOT_FOUND` | 근거 문장은 받은 답에서 글자 그대로 복사해야 한다 |
| `BAD_ENUM`, `BAD_INPUT` | 항목 이름과 값을 design 2절과 맞춘다 |
| `TOO_MANY_REQUESTS` | 1분 뒤 다시 한다 (분당 120회) |
| `FORBIDDEN_ORIGIN` | 다른 사이트에서 부를 수 없다. 서버의 자기 화면에서 쓴다 |
| "말로 입력" 칸이 없다 | `LLM_CHAT`이 `1`인 터미널에서 서버를 켰는지 본다 |
| `LLM_CONFIG` | 키, 모델 이름, 패키지 설치를 확인한다 |
| `LLM_BUSY`, `LLM_DOWN` | 잠시 뒤 다시 하거나 값을 직접 고른다 |
| `LLM_LIMIT` | 하루 횟수를 넘었다. `LLM_DAILY`를 확인한다 |
| 외부 주소의 첫 응답이 느리다 | 잠든 서버가 깨는 중이다. 1분쯤 기다린다 |
