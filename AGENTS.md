# AI 코딩 도구용 지침

- 먼저 읽을 것: `minwon-pingpong/HANDOFF.md`, `minwon-pingpong/src/PROGRESS.md`. 요구사항은 `minwon-pingpong/specs/spec.md`가 기준이다.
- 작업 방법과 함께 고칠 파일은 `CONTRIBUTING.md`에 있다.
- 고친 뒤 `minwon-pingpong`에서 `python check.py`를 통과시킨다.
- 시나리오 재현키 `a9a0e55a`, `afcefa5f`, `1260e7a7`, `7575cbbd`는 바꾸지 않는다.
- 판정은 코드 규칙만 한다. LLM이 판정하거나 카드를 다시 쓰게 만들지 않는다.
- 판정 서버는 Python 표준 라이브러리만 쓴다. 외부 패키지는 `src/agent.py`(말로 입력)만 쓴다.
- 화면은 `minwon-pingpong/ui`(React, Astryx)를 고쳐 빌드한다. `src/web`은 빌드 결과라 직접 고치지 않는다. 컴포넌트는 `ui/AGENTS.md`를 따른다.
- 화면과 카드의 설명은 짧은 말로 쓴다. 기관에 보내는 "복사할 글"은 완전한 문장으로 둔다.
- 법령 문구를 기억으로 쓰거나 고치지 않는다.
- 저장소는 공개다. 키·토큰·개인정보를 넣지 않는다. 요금이 드는 서버를 쓰지 않는다. 외부 LLM API는 사용자가 키를 넣고 켠 경우에만 부른다.
- 검수 신청 전 릴리즈 설명·자원 설정·반영 범위를 사용자에게 보여 주고 명시적으로 승인받는다. "배포 전까지 준비"를 검수 신청 허가로 해석하지 않는다.
- 배포, 가입, 제출은 사람이 한다.
- 문서는 한국어로 짧게, 표를 먼저 쓴다.
