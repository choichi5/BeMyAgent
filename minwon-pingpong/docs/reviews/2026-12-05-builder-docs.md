# 공식 빌더 가이드 확인

| 항목 | 범위 |
|---|---|
| 확인일 | 2026-12-05 |
| 방법 | 사용자 Chrome의 공식 가이드 탭에서 메뉴·분류 버튼·MCP 등록 방식 탭을 직접 눌러 본문 확인 |
| 구분 | **문서**는 공식 가이드의 설명, **관찰**은 이번에 누른 화면, **미확인**은 실제 동작 증거가 없는 것 |
| 하지 않은 일 | 로그인·가입·키 생성·저장·업로드·모델 실행·릴리즈 생성·배포·제출 |
| 제한 | 실제 빌더 편집기와 계정 값은 다른 조사 기록을 따른다. 이 문서의 문서상 동작은 실행 검증 결과가 아니다 |

## 기존 계획 정정

| 기존 표현 | 확인한 내용 | 계획에 반영할 것 |
|---|---|---|
| 이용자는 Marketplace 공개 뒤에만 실행할 수 있으므로 심사에도 공개가 필요할 수 있음 | **문서:** 공급자 릴리즈 Endpoint는 Marketplace 공개 여부와 무관하게 직접 호출할 수 있다. 이용자 Marketplace API와 다른 경로다. [릴리즈 Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints) | 사업자 자격·상품 공개를 선행 조건으로 두지 않는다. 대회 제출 경로는 대회 안내와 대조한다 |
| Git 빌드는 잠들지 않고 같은 플랫폼이라 빠름 | **미확인:** 배포 중 시간당 과금은 명시되어 있으나 무휴면·지연 보장은 없다. [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) | 가용성·첫 호출 지연을 실측한다. 빠르다고 추천하지 않는다 |
| MCP는 8080 금지 | **문서:** 직접 띄우는 컨테이너 포트의 조건이다. 1024~65535 중 8080 제외, 기본 8000. 외부 MCP URL 포트에 대한 일반 금지로 설명하지 않는다. [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) | 현재 서버 8000과 맞지만 외부 연결과 혼동하지 않는다 |
| Git URL과 `src/Dockerfile`이면 바로 됨 | **미확인:** Git URL, 브랜치/ref, Dockerfile 경로만 설명한다. build context와 root directory의 기준·설정은 없다. [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) | 현재 Dockerfile의 COPY 경로를 플랫폼 빌드 컨텍스트와 먼저 대조한다 |
| 웹 대화는 이전 질문을 기억하지 않음 | **문서 확인:** Marketplace 웹 작업·Trial과 Playground는 세션 기능 없이 실행한다. API는 세션 컨텍스트 카드와 `session_id`로 이어갈 수 있다. [웹 실행](https://docs.be-myagent.ai/user-guide/agent/run), [세션 컨텍스트](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history) | 웹의 제약을 API에도 적용하지 않는다. 이어 묻기 시험은 배포 API에서 한다 |
| 도구 결과를 채팅 출력에 바로 이어 원문 보존 가능 | **미확인:** MCP 카드 도구 모드는 도구 세트, 단독 실행은 DataFrame 응답을 낸다. 입력 포트도 없다. Agent 응답은 모델의 최종 답변이다. [MCP 도구](https://docs.be-myagent.ai/provider-guide/flow/nodes/mcp-tools), [에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent) | 현재 Agent 도구 호출의 결과를 곧바로 출력할 수 있다고 약속하지 않는다. 원문 보존은 별도 시험·구성 검토 항목 |
| 외부 연결은 검수 뒤 사용 | **문서:** 외부 MCP 연결 자체에는 릴리즈·배포 단계가 없고 연결 성공 뒤 바로 사용 가능하다. 직접 배포 MCP는 릴리즈 검수를 거친다. [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) | 플랫폼 기능과 기존 운영사무국 회신의 별도 외부 도구 검수 조건을 구분한다 |
| 최근 호출에서 도구 입력까지 반드시 캡처 가능 | **문서 간 상세 차이:** 모니터링은 카드 입출력 상세 확인을 안내하지만, 연결된 호출 상세 문서는 시각·버전·출처·상태·시간·오류를 설명한다. [모니터링](https://docs.be-myagent.ai/provider-guide/start/first-agent-operation), [호출 상세](https://docs.be-myagent.ai/provider-guide/flow/editor/traces) | 실제 배포 후 열어 확인한다. 도구 인자 로그가 반드시 제공된다고 쓰지 않는다 |

## 제작·노드·모델 확인

| 항목 | 공식 설명과 적용 |
|---|---|
| 기본 흐름 | 채팅 입력 → 에이전트 → 채팅 출력. MCP 도구의 도구 세트를 에이전트의 도구에 연결한다. 지시문에서 사용할 도구와 조건을 정한다. 연결만으로 매 요청 호출이 보장되지는 않는다. [에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent) |
| 리소스 모델 | 운영자 제공 모델과 사용자가 키를 넣는 커넥터는 다르다. 커넥터 Provider는 KakaoCloud A2S·Anthropic·OpenAI·Google·Bedrock이다. 운영자 제공 모델의 구체 이름은 이 문서에서 보장하지 않는다. [Model Connectors](https://docs.be-myagent.ai/provider-guide/flow/editor/models) |
| 파라미터 | 파라미터 제어를 켠 뒤 해당 값 스위치도 켜야 전송된다. 모델이 지원하지 않는 값을 보내면 오류가 날 수 있다. 현재 날짜 도구는 기본 켜짐이며 프로젝트에서는 불필요하므로 꺼둘 대상이다. [에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent) |
| 노드 목록 | 파일/Knowledge, 입출력, 데이터 소스, 모델/에이전트, 프롬프트/LLM, 데이터 처리, 흐름 제어, 유틸리티, 번들로 나뉜다. API 요청·파서·유형 변환·Data 작업은 고정 흐름 검토 후보이며 이번에 대체 구현하지 않았다. [카드별 설명](https://docs.be-myagent.ai/provider-guide/flow/nodes) |
| 저장 | 저장한 플로우가 Playground와 릴리즈의 기준이다. 저장 전 수정은 Playground에 반영되지 않는다. [편집기](https://docs.be-myagent.ai/provider-guide/flow/editor) |
| Playground | 출력 카드에 들어온 값만 보인다. 중간 값은 카드 단독 실행 또는 임시 출력 연결로 볼 수 있다. 단독 실행은 앞 카드 출력 대신 카드의 입력 텍스트를 쓴다. 운영 호출 수에서 제외된다는 설명을 모델 호출 무료로 해석하지 않는다. [편집기](https://docs.be-myagent.ai/provider-guide/flow/editor#run-playground) |
| 하네스 | 최대 도구 호출 수·실행 시간·허용/차단 도구·도구 결과 글자 상한을 플랫폼이 강제한다. 상한은 도구 응답을 잘라 넣는 길이로만 설명되어 있다. 기본값·허용 최댓값·`content`와 `structuredContent` 합산 여부는 미확인이다. [하네스](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent-harness) |

## MCP Git 빌드와 외부 연결

| 항목 | 직접 배포 | 외부 연결 |
|---|---|---|
| 준비 | Git Dockerfile 또는 등록 이미지 | 공인 Streamable HTTP Endpoint |
| 단계 | 생성 → 릴리즈 → 보안 검수 → 배포 | URL·헤더 입력 → 연결 확인 |
| 편집기 선택 상태 | 운영 중 | 사용 가능 |
| MCP 자원 사용료 | 운영 중 시간당 | 없음 |
| MCP 상품 등록 | 가능 | 불가 |

출처: [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp). 이번에는 문서의 `Git 소스 빌드`와 `외부 MCP 연결` 탭을 눌러 비교했다. 외부 연결은 인증 헤더 최대 10개이며 저장한 값은 다시 보이지 않는다. 연결 실패 뒤 수정·저장하면 다시 검사한다.

직접 배포 MCP의 릴리즈는 도구 이름·설명·입력 형식을 고정한다. 운영 중 다른 정의를 내면 해당 도구가 제외되고 호출이 막힌다. 민감값을 포함한 인자·결과 차단도 설명되어 있으므로 실제 주민 데이터 대신 가상 사례로 검증한다.

## 릴리즈·API·세션 시험

| 항목 | 확인한 기준 |
|---|---|
| 릴리즈 | 저장한 플로우의 고정본이다. 뒤에 편집기를 고쳐도 기존 릴리즈는 변하지 않는다. 새 릴리즈마다 보안 검수가 필요하다. 승인 소요 시간은 고정값이 없고 상태로 확인한다. [릴리즈](https://docs.be-myagent.ai/provider-guide/releases) |
| 자원 | Agent 릴리즈는 최소 1 vCPU / 2 GB, 인스턴스 기본 1개. 배포 확인창에서 예상 시간당 사용료를 확인한다. [릴리즈](https://docs.be-myagent.ai/provider-guide/releases) |
| 주소 | 공개 전에는 릴리즈 상세의 `https://<slug>-<hash>.<domain>/agent/v1/run`, 공개 후에는 별도 공개 주소가 있다. 공급자 설정 API 키를 `x-api-key`로 보낸다. [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints) |
| 응답 | 답변 위치는 `outputs[0].outputs[0].results.message.text`다. HTTP 200뿐 아니라 본문·재현키·행동·수신처·근거·카드 원문을 확인해야 한다. [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints) |
| 세션 요청 | 세션 카드를 쓴 API는 `session_id`를 재사용한다. 생략하면 서버가 발급해 응답한다. 세션 카드 없는 흐름에도 같은 생성·쿼터가 적용되는지는 이 문서만으로 확정할 수 없다. [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints#sessions-and-files) |
| 동시 세션 | API 키당 2개, Agent당 20개. 마지막 요청 후 6분간 사용 중으로 본다. 초과 시 실행 없이 HTTP 200과 혼잡 메시지가 올 수 있다. 마지막 요청 후 6시간 또는 생성 후 24시간이면 정리되며 끝난 ID는 409다. [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints#sessions-and-files) |
| 반복 시험 | 세션을 사용하는 최종 흐름이면 새 대화 40건을 짧게 몰지 않는다. 두 새 세션 단위로 6분을 넘겨 기다리는 보수적 일정 또는 운영자가 확인한 시험 방법을 쓴다. 세션을 재사용해 40건 독립성 조건을 훼손하지 않는다 |
| 빈도 | 같은 IP·같은 주소 600건/분, API 키 70건/분. 같은 IP 60초 600건 초과는 24시간 차단이다. [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints) |

## 비용 확인

| 항목 | 확인 / 미확인 |
|---|---|
| 공급자 자원 과금 | Agent와 직접 배포 MCP는 배포부터 중지까지 시간당 사용료가 붙는다. 호출 0건, Marketplace 미공개여도 같다. 따라서 외부 무료 MCP를 쓰는 안도 **빌더 Agent 자원 사용료**는 남는다. [릴리즈](https://docs.be-myagent.ai/provider-guide/releases), [FAQ](https://docs.be-myagent.ai/provider-guide/qna) |
| 자동 배포 | 미배포 릴리즈의 Marketplace 등록 검수 요청은 자동 배포를 일으키며 그때부터 과금된다. 공개 중지만 해서는 자원 사용료가 멈추지 않는다. [상품 등록](https://docs.be-myagent.ai/provider-guide/marketplace/register-agent) |
| 이용자 요금 | Marketplace 이용자는 성공한 Agent 작업/질문 또는 MCP 도구 호출 단위로 과금한다. 이것을 공급자 자원 단가와 혼합하지 않는다. [이용자 사용량](https://docs.be-myagent.ai/user-guide/my-space/usage) |
| 크레딧 정책 | MCP 상품 문서는 크레딧 제공 기간에는 이용자 크레딧 차감을 설명한다. 이것만으로 공급자 크레딧의 소진 뒤 중단·초과 청구·충전 정책을 확정할 수 없다. [MCP Server](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) |
| 아직 필요한 값 | Agent 및 Git MCP 시간당 단가, 모델별 입력·출력 단가, 공급자 크레딧 소진 정책, 12/21까지 유지 가능한 배정액·기간. 문서 사이트의 `크레딧` 검색은 결과 없음, 공식 도메인 웹 검색에서도 별도 정책을 찾지 못했다 |
| 프로젝트 규칙 | 대회 크레딧 사용이 “요금이 드는 서버를 쓰지 않는다”는 사용자 규칙에 부합한다고 문서만으로 단정하지 않는다. 실제 단가와 소진 정책 확인 전 무료·충분·자동 유지라고 쓰지 않는다 |

## 결과·로그 보관 확인

| 저장 종류 | 문서상 동작 | 프로젝트 영향 |
|---|---|---|
| 세션 컨텍스트 | 플랫폼 세션 저장소에 이전·새 대화를 저장. 기본 불러오기 100메시지·40,000자. 이 숫자는 하네스 도구 결과 상한이 아니다. [세션](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history) | 기존 “대화 저장 안 함”은 자체 판정 서버 범위로 한정해야 한다. 세션 추가 여부는 설계 결정 |
| Marketplace 결과 | 결과 보관 1~90일, 초기값 7일. 학습 사용 초기값은 사용 안 함. API 작업도 이용자 실행 및 결과에 기록된다. [상품 데이터](https://docs.be-myagent.ai/provider-guide/marketplace/register-agent), [이용자 API](https://docs.be-myagent.ai/user-guide/agent/external-call) | 심사에 Marketplace가 필요 없으면 결과 보관을 90일로 늘릴 이유도 없다. 불필요한 보관 확대를 계획하지 않는다 |
| 공급자 호출 기록 | 최근 호출에 시각·릴리즈·출처·상태·시간·오류가 쌓인다. 몇 분 지연될 수 있고, 500 예외·중지된 Endpoint 404·Playground 실행은 안 남는다. [호출 상세](https://docs.be-myagent.ai/provider-guide/flow/editor/traces) | 로그가 없다는 이유만으로 미실행으로 판정하지 않는다. 시험 스크립트가 응답과 오류를 별도로 기록해야 한다 |
| 미확인 | 공급자 호출 입력·출력의 정확한 저장 기간, 세션 삭제 후 백업·감사 로그 잔존, 마스킹 시점·범위 | 실제 개인정보를 입력하지 않고 가상 시나리오로 검증한다. 개인정보 무저장을 약속하지 않는다 |

## 실제 방문한 메뉴

| 관찰 경로 | 확인 페이지 |
|---|---|
| 사용자 가이드 → Agent 분류 펼치기 → 실행과 결과 / API 호출 | [시작하기](https://docs.be-myagent.ai/user-guide/getting-started), [실행](https://docs.be-myagent.ai/user-guide/agent/run), [API](https://docs.be-myagent.ai/user-guide/agent/external-call) |
| 공급자 가이드 → 제작 펼치기 → 리소스 등록 → MCP Server → 외부 MCP 연결 탭 | [공급자 개요](https://docs.be-myagent.ai/provider-guide), [MCP](https://docs.be-myagent.ai/provider-guide/flow/editor/mcp) |
| 제작 → 카드별 설명 → 하네스 / MCP 도구 / 세션 컨텍스트 | [목록](https://docs.be-myagent.ai/provider-guide/flow/nodes), [하네스](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent-harness), [MCP 도구](https://docs.be-myagent.ai/provider-guide/flow/nodes/mcp-tools), [세션](https://docs.be-myagent.ai/provider-guide/flow/nodes/message-history) |
| 배포와 공개 펼치기 → 릴리즈 / Endpoint / 모니터링 / 호출 상세 | [릴리즈](https://docs.be-myagent.ai/provider-guide/releases), [Endpoint](https://docs.be-myagent.ai/provider-guide/testing/endpoints), [모니터링](https://docs.be-myagent.ai/provider-guide/start/first-agent-operation), [호출 상세](https://docs.be-myagent.ai/provider-guide/flow/editor/traces) |
| 문서 링크와 확인한 URL로 추가 열람 | [편집기](https://docs.be-myagent.ai/provider-guide/flow/editor), [모델](https://docs.be-myagent.ai/provider-guide/flow/editor/models), [에이전트](https://docs.be-myagent.ai/provider-guide/flow/nodes/agent), [워크스페이스](https://docs.be-myagent.ai/provider-guide/account), [상품 등록](https://docs.be-myagent.ai/provider-guide/marketplace/register-agent), [이용자 사용량](https://docs.be-myagent.ai/user-guide/my-space/usage) |
| 레퍼런스 펼치기 → FAQ, 사이트 검색 `크레딧` | [FAQ](https://docs.be-myagent.ai/provider-guide/qna). 검색 결과 없음 |

탭은 시작할 때의 사용자 가이드 시작하기 화면으로 돌려두었다. 공식 가이드의 문구를 실행 결과로 표기하지 않았으며, 코드·프롬프트·재현키는 수정하지 않았다.
