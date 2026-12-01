# 함께 개발하기

## 처음 5분
1. 저장소를 받는다.

```powershell
git clone https://github.com/choichi5/BeMyAgent.git
```

2. `minwon-pingpong` 폴더에서 점검을 돌린다. Python 3.12만 있으면 된다.

```powershell
python check.py
```

3. 서버를 켜고 http://127.0.0.1:8000 의 예시 버튼을 눌러 본다.

```powershell
python src/server.py
```

읽는 순서: [HANDOFF](minwon-pingpong/HANDOFF.md) → [spec](minwon-pingpong/specs/spec.md) → [design](minwon-pingpong/specs/design.md). 진행 상황은 [PROGRESS](minwon-pingpong/src/PROGRESS.md).

## 일하는 순서
1. `main`에서 브랜치를 딴다. 이름은 `feat/…`, `fix/…`, `docs/…`.
2. 한 브랜치에 한 가지만 바꾼다. 겹치는 파일이 있으면 먼저 말한다(`render.py`, `service.py`, `제안서.md`가 자주 겹친다).
3. `python check.py`가 통과하면 PR을 만든다. 서식의 칸을 채운다.
4. CI가 통과하고 다른 한 명이 보면 합친다. 혼자 작업 중이면 CI만 본다.
5. 남은 일과 결정은 PROGRESS에 한 줄 남긴다.

## 바꿀 때 함께 볼 것

| 바꾸는 것 | 함께 고칠 것 |
|---|---|
| 판정 규칙 (`reference/engine.py`, `service.py`) | spec → 엔진 → golden → 제안서 → 영상 대본. 재현키가 바뀌면 PR에 적는다 |
| 카드 글 (`render.py`) | design 4절, `ui/src/ResultCard.jsx`의 줄 머리 처리, 제안서 5절, 영상 대본 |
| 화면 (`ui/src`) | `ui`에서 `npm run build` 하고 `src/web`도 커밋. `python src/ui_smoke.py --no-llm`. 보이는 모양이 바뀌면 `python src/ui_smoke.py`로 GIF도 다시 |
| 도구 입력 (`server.py`의 스키마) | design 2절, `prompt.md`, `service.py` 검증 |
| 프롬프트 (`prompt.md`) | `llm_eval.py` 다시 실행 (계정 사용량이 든다) |
| 법령 문구 (`basis.json`) | 국가법령정보센터 원문, design 8절 |
| 외부 도구·모델 | `증빙_설명자료.md` 2절 (밝히지 않으면 심사에서 빠질 수 있다) |
| 새 파이썬 파일 | `src/Dockerfile`의 COPY 줄 |

## 하지 않는 것
- 키·토큰·개인정보를 커밋하지 않는다. 저장소는 **공개**다. 키는 터미널 환경변수로만 쓴다.
- 테스트를 맞추려고 규칙이나 정답 재현키를 바꾸지 않는다.
- 법령을 기억으로 쓰지 않는다.
- `LLM_CHAT`을 켠 채 외부 주소에 올릴 때는 지출 한도를 먼저 정한다.
- 12/9 밤 기능 동결 뒤에는 오류만 고친다. 12/11 15:00부터 12/21까지는 배포한 것을 **아무것도 바꾸지 않는다**(규정). 서버의 Auto-Deploy도 끈다.

## AI 코딩 도구
[AGENTS.md](AGENTS.md)를 읽게 한다. Claude Code는 `CLAUDE.md`로 자동으로 읽는다.
