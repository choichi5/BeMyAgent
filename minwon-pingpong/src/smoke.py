"""스모크 테스트: 서버를 띄워 시나리오 4개를 REST와 MCP로 부르고 정답 재현키를 확인한다. 실행: python smoke.py"""
import json
import threading
import urllib.error
import urllib.request

import server
import service

httpd = server.make(port=0)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{httpd.server_address[1]}"


def http(path, body=None, headers=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            raw = r.read()
            return r.status, json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


DONG, MYEON = "경기도 한빛시 새솔동 12", "경기도 한빛시 솔내면 34"
NO = "해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다."


def walk(address, **kw):
    return dict(facility="보도도로", address=address, place="도로", **kw)


def city(**kw):  # 기관 이름은 일부러 회신에 적힌 모양으로 보낸다
    return dict(reply_text=NO, quote="우리 시 소관이 아니므로", from_agency="한빛시청", disposition="소관아님",
                transferred=False, named_agency="경기도청", channel="전자", claimed={"road": "지방도"}) | kw


S3 = {"facts": dict(facility="신호표지", address=DONG, place="도로"),
      "reply": dict(reply_text="신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.", quote="경찰서 위탁 사무이므로",
                    from_agency="시청", disposition="소관아님", transferred=False, named_agency="한빛경찰서", channel="전자"),
      "history": [dict(from_agency="한빛경찰서 교통과", disposition="소관아님", transferred=True, named_agency="시청",
                       channel="전자", quote="신호기는 시청 소관")]}
CASES = [
    ("route_report", walk(DONG, text="보도블록이 깨져서 휠체어가 못 지나가요"), "a9a0e55a", ["한빛시장", "유력", "도로법 제23조제2항제3호"]),
    ("judge_reply", {"facts": walk(MYEON), "reply": city()}, "afcefa5f", ["이송 요청", "한빛시장", "제16조제1항", "제13조제4항"]),
    ("judge_reply", {"facts": walk(DONG), "reply": city()}, "1260e7a7", ["재검토 요청", "한빛시장", "국가지원지방도"]),
    ("judge_reply", S3, "7575cbbd", ["조정 요청", "국민권익위원회", "이송 1회", "신호기는 시청 소관"]),
    ("route_report", walk(DONG, text="보도가 무너져서 구멍이 났어요"), "6c0ad222", ["119", "112"]),
]
assert http("/healthz")[1]["ok"]
headers = {"Accept": "application/json, text/event-stream", "MCP-Protocol-Version": server.PROTOCOL}
init = {"jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2099-01-01", "capabilities": {}, "clientInfo": {"name": "smoke", "version": "1"}}}
assert http("/mcp", init)[1]["result"]["protocolVersion"] == server.PROTOCOL
assert http("/mcp", {"jsonrpc": "2.0", "method": "notifications/initialized"}, headers) == (202, None)
listing = {"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
assert {t["name"] for t in http("/mcp", listing, headers)[1]["result"]["tools"]} == {"route_report", "judge_reply", "get_basis", "prepare_petition"}
assert http("/mcp", listing, {**headers, "MCP-Protocol-Version": "2099-01-01"})[0] == 400
for tool, args, key, words in CASES:
    status, out = http("/api/" + tool, args)
    assert status == 200 and out["key"] == key, (tool, key, status, out)
    assert all(w in out["display_markdown"] for w in words), (key, out["display_markdown"])
    mcp = http("/mcp", {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": tool, "arguments": args}})[1]
    assert mcp["result"]["structuredContent"] == out and not mcp["result"]["isError"], mcp
assert "복사할 글" not in http("/api/route_report", CASES[4][1])[1]["display_markdown"]  # 긴급에는 초안 없음


def error(tool, args):
    return http("/api/" + tool, args)[1]["error"]


assert error("judge_reply", {"facts": walk(DONG), "reply": city(quote="없는 말")}) == "QUOTE_NOT_FOUND"
for blank in (" ", "\t\n"):
    assert error("judge_reply", {"facts": walk(DONG), "reply": city(reply_text=blank)}) == "BAD_INPUT"
    assert error("judge_reply", {"facts": walk(DONG), "reply": city(quote=blank)}) == "QUOTE_NOT_FOUND"
    assert error("judge_reply", {"facts": walk(DONG), "reply": city(from_agency=blank)}) == "BAD_INPUT"
    pole = service.call("route_report", dict(facility="전주통신주", address=DONG, place="도로", owner_tag=blank))["result"]
    assert pole["candidates"] == [] and pole["ask"] == ["owner_tag"], pole
assert error("judge_reply", {"facts": walk(DONG), "reply": city(reply_text="가" * 4001)}) == "TOO_LONG"
assert error("judge_reply", {"facts": walk(DONG), "reply": city(claimed={"address": MYEON})}) == "BAD_INPUT"
assert error("judge_reply", {"facts": walk(DONG), "reply": city(transferred="false")}) == "BAD_INPUT"
assert error("judge_reply", {"facts": walk(DONG), "reply": city(), "history": [1]}) == "BAD_INPUT"
assert error("route_report", {"facility": "다리"}) == "BAD_ENUM"
assert error("route_report", []) == "BAD_INPUT"
assert error("get_basis", {"basis_ids": ["x"]}) == "BAD_ENUM"
other = http("/api/judge_reply", {"facts": walk(MYEON), "reply": city(from_agency="충청남도청")})[1]
assert (other["result"]["action"], other["result"]["send_to"]) == ("이송요청", "충청남도청")
assert "**보낼 곳:** 충청남도청" in other["display_markdown"] and "| 1 | 충청남도청 |" in other["display_markdown"]
assert http("/api/route_report", walk(DONG), {"Origin": "https://example.com"})[0] == 403
assert http("/api/route_report", {"text": "가" * 100000})[0] == 413

# 모든 근거 ID가 응답한다
out = service.call("get_basis", {"basis_ids": list(service.engine.BASIS)})
assert len(out["result"]) == len(service.engine.BASIS) and all(e["effective"] and e["text"] for e in out["result"] if e["id"] not in ("L-TAG", "L-NONE"))

# 기관 이름 통일
for name, region, want in [
    ("한빛시청", "시_동", "시장"), ("시 도로과", "시_동", "시장"), ("경기도 한빛시", "시_동", "시장"), ("한빛시장", "시_동", "시장"),
    ("서울특별시청", "특광역시_동", "특별시장·광역시장"), ("부산시청", "모름", "특별시장·광역시장"), ("가람군청", "군", "군수"),
    ("서울특별시 다온구청", "특광역시_동", "구청장"), ("경기도청", "시_동", "도지사"), ("경기도", "시_동", "도지사"),
    ("충청남도지사", "군", "도지사"), ("한빛경찰서 교통과", "시_동", "경찰서장(위탁)"), ("경기남부경찰청", "시_동", "시·도경찰청장(위임)"),
    ("수원국토관리사무소", "시_읍면", "국토교통부장관"), ("서울지방국토관리청", "시_읍면", "국토교통부장관"),
    ("새솔아파트 관리사무소", "시_동", "공동주택 관리주체(관리사무소)"), ("한국전력공사", "시_동", "한국전력공사"),
]:
    assert service.agency(name, region)[0] == want, (name, service.agency(name, region), want)

# 묶음 이름: 시장이 폐기물 회신을 '소관 아님'으로 보내면 재검토 요청 (design §2.1)
trash = {"facts": dict(facility="방치폐기물", address=DONG, place="도로"), "reply": city(claimed={})}
assert service.call("judge_reply", trash)["result"]["action"] == "재검토요청"

# 지역 이름이 아닌 말을 동으로 읽지 않는다
for address, want in [("경기도 한빛시 솔내로 12 상가", "모름"), ("경기도 한빛시 솔내로 길가", "모름"), ("경기도 한빛시 솔내로 3 나동", "모름"),
                      ("서울특별시 중구 을지로3가 1", "특광역시_동"), ("서울특별시 중구 다동 1", "특광역시_동"), ("제주시 연동 1", "특별자치")]:
    assert service.engine.region_of(address) == want, (address, service.engine.region_of(address))

# 도로가 아닌 재검토 글에는 도로 예외를 묻지 않는다
md = service.call("judge_reply", trash)["display_markdown"]
assert "우회국도" not in md and "근거를 알려" in md and '"우리 시 소관이 아니므로"라고 하셨습니다' in md, md
# 어디로 이송했는지 모르면 받은 기관에 묻게 한다
md = service.call("judge_reply", {"facts": walk(DONG), "reply": city(named_agency=None, transferred=True)})["display_markdown"]
assert "이송처 확인" in md, md
# 답할 칸이 없는 질문(설치자)은 묻지 않고 안내하며, 질문도 글도 없는 카드에는 할 일을 적는다
md = service.call("route_report", dict(facility="가로등", address=DONG, place="도로"))["display_markdown"]
assert service.render.INSTALLER_NOTE in md and "추가 정보" not in md, md
for facts in (walk("세종특별자치시 한솔동 1"), dict(facility="가로등", address=DONG, place="공공장소"),
              dict(facility="신호표지", address="세종특별자치시 한솔동 1", place="도로")):
    md = service.call("route_report", facts)["display_markdown"]
    notes = ("추가 정보", service.render.INSTALLER_NOTE, service.render.NO_AGENCY_NOTE)
    assert "동·읍·면" not in md and any(n in md for n in notes), md
sejong = {"facts": dict(facility="신호표지", address="세종특별자치시 한솔동 1", place="도로"), "reply": city(claimed={})}
assert service.call("judge_reply", sejong)["result"]["action"] == "이송요청"
# 카드에 적힌 조문 줄로 근거를 볼 수 있다
card = service.call("route_report", walk(DONG))["display_markdown"]
line = next(x for x in card.split("\n") if x.startswith("- 도로법"))
assert service.call("get_basis", {"basis_ids": [line]})["result"][0]["id"] == "L-23-2-3"
assert error("get_basis", {"basis_ids": [{"id": 1}]}) == "BAD_INPUT"

# 개인정보 가림 (FR-11)
pii = walk(DONG, text="담당자: 홍길동 010-1234-5678, 900101-1234567, 031) 123-4567 김철수 주무관")
card = service.call("route_report", pii)["display_markdown"]
assert not any(w in card for w in ("홍길동", "1234-5678", "900101", "123-4567", "김철수")), card
for number, marker in [
    ("01012345678", "[전화번호]"), ("0212345678", "[전화번호]"), ("0311234567", "[전화번호]"),
    ("07012345678", "[전화번호]"), ("010 - 1234 - 5678", "[전화번호]"), ("031 - 123 - 4567", "[전화번호]"),
    ("031) 123-4567", "[전화번호]"), ("0001011234567", "[주민번호]"), ("000101 - 1234567", "[주민번호]"),
]:
    masked = service.call("route_report", walk(DONG, text=f"정보: {number}"))["display_markdown"]
    assert number not in masked and marker in masked, (number, masked)
assert service.render.mask("2026-12-06 도로법 제23조제2항제3호") == "2026-12-06 도로법 제23조제2항제3호"

assert "(가)" not in card
assert [service.render.josa(w, "이", "가") for w in ("시장", "경기도지사", "경찰서장(위탁)")] == ["시장이", "경기도지사가", "경찰서장(위탁)이"]

# 다음 행동 9종의 카드가 모두 만들어진다
variants = [city(disposition="처리"), city(disposition="보류"), city(disposition="불명"), city(transferred=True),
            city(channel="전화"), city(named_agency=None, transferred=True)]
for v in variants:
    out = service.call("judge_reply", {"facts": walk(MYEON), "reply": v})
    assert "display_markdown" in out, out
out = service.call("judge_reply", {"facts": walk(DONG, text="무너짐 붕괴"), "reply": city()})
assert out["result"]["action"] == "긴급안내" and "복사할 글" not in out["display_markdown"]

codes = [http("/api/route_report", {"facility": "다리"})[0] for _ in range(server.RATE)]
assert codes[-1] == 429 and http("/healthz")[0] == 200  # 속도 제한
assert server.allowed("127.0.0.1", __import__("time").monotonic() + server.WINDOW + 1)

assert service._address("한빛시 새솔동 7 앞 길가") == "한빛시 새솔동 7"
assert service.render.name_of("시장·군수·구청장", DONG) == "한빛시장"
assert service.render.name_of("시장·군수·구청장", "") == "시장·군수·구청장"
assert service._address("한빛시 새솔로 12-3번지 앞") == "한빛시 새솔로 12-3번지"

# 웹 화면: 빌드된 파일이 열리고, 바깥 자원을 부르지 않으며, 다른 파일에는 닿지 않는다
with urllib.request.urlopen(BASE + "/", timeout=5) as r:
    page, policy = r.read().decode(), r.headers["Content-Security-Policy"]
    assert r.status == 200 and "민원 핑퐁 종결자" in page and "frame-ancestors 'none'" in policy
    assert "script-src 'self';" in policy and "//" not in page.replace("</", ""), page
for name, kind in (("app.js", "text/javascript"), ("app.css", "text/css"), ("PretendardVariable.woff2", "font/woff2")):
    assert "/" + name in server.FILES, name
    with urllib.request.urlopen(f"{BASE}/{name}", timeout=5) as r:
        assert r.status == 200 and r.headers["Content-Type"].startswith(kind) and "Content-Encoding" not in r.headers, name
req = urllib.request.Request(BASE + "/app.js", headers={"Accept-Encoding": "gzip"})
with urllib.request.urlopen(req, timeout=5) as r:
    assert r.headers["Content-Encoding"] == "gzip" and __import__("gzip").decompress(r.read()) == server.FILES["/app.js"][1]
for path in ("/server.py", "/../server.py", "/web/app.js", "/%2e%2e/server.py"):
    assert http(path)[0] == 404, path
# 화면 코드는 글자를 HTML로 해석하지 않는다
for p in (service.HERE.parent / "ui" / "src").glob("*.jsx"):
    assert "innerHTML" not in p.read_text(encoding="utf-8"), p.name
server._hits.clear()
assert http("/api/route_report", CASES[0][1], {"Origin": BASE})[0] == 200
assert http("/api/route_report", CASES[0][1], {"Origin": "http://evil.example", "Host": "evil.example"})[0] == 403

# 평가 문장 20건의 기대값이 도구 결과와 맞는지
for c in json.loads((service.HERE / "eval_cases.json").read_text(encoding="utf-8")):
    got = service.call(c["tool"], c["args"])["result"]
    assert all(got[k] == v for k, v in c["expect"].items()), (c["id"], got)
    # LLM이 도구 입력을 만들 수 있게, 말한 문장에 주소와 회신 원문이 있어야 한다
    a = c["args"]
    facts, reply = a.get("facts", a), a.get("reply", {})
    assert all(s in c["say"] for s in (facts.get("address", ""), reply.get("reply_text", ""))), c["id"]

# 결론이 달라지는 경우: 2-가와 2-나는 서로의 결론을 가리킨다. 도로가 아니거나 처리하겠다는 답이면 없다
flip = [service.call("judge_reply", {"facts": walk(a), "reply": city()})["display_markdown"] for a in (MYEON, DONG)]
assert "동 지역, 시·군·구도 → 재검토 요청" in flip[0] and "읍·면 지역, 우회국도·지정국도 → 이송 요청" in flip[1], flip
assert "국가지원지방도 → 이송 요청 (확인 필요)" in flip[1], flip[1]
for args in (trash, {"facts": walk(DONG), "reply": city(disposition="처리")}):
    assert "바뀌는 조건" not in service.call("judge_reply", args)["display_markdown"]
assert "바뀌는 조건" not in service.call("route_report", CASES[4][1])["display_markdown"]

# 말로 입력은 켜지 않으면 닫혀 있고, 잘못된 대화는 AI를 부르기 전에 거절한다
assert http("/healthz")[1]["chat"] is server.agent.on() is False and http("/api/chat", {"messages": []})[0] == 404
for bad in (None, [], [1], [{"role": "system", "text": "x"}], [{"role": "user"}], [{"role": "assistant", "text": "x"}],
            [{"role": "user", "text": "x"}] * 13, [{"role": "user", "text": "x", "y": 1}]):
    assert server.agent.answer(bad, server.TOOLS)["error"] in ("BAD_INPUT", "BAD_ENUM"), bad

httpd.shutdown()
print("SMOKE OK", len(CASES), "시나리오, REST + MCP")
