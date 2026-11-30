"""검증: LLM 없이 확인할 수 있는 것 전부. 실행: python verify.py  (문제가 있으면 목록을 찍고 실패)"""
import itertools
import json
import random

import server
import service
from engine import GOV, LOCAL, MAYOR, METRO, MOLIT, route

problems = []


def check(ok, what):
    if not ok:
        problems.append(what)


# ── 1. design §3.1 도로 규칙표 (표를 따로 옮겨 적어 엔진과 대조) ──────
REGIONS = ("시_동", "시_읍면", "군", "특광역시_동", "특광역시_읍면")
ADDRESS = dict(zip(REGIONS, ("경기도 한빛시 새솔동 12", "경기도 한빛시 솔내면 34", "충청남도 가람군 나루읍 1",
                             "서울특별시 다온구 하늘동 1", "인천광역시 바다군 섬면 1")))
N = "확인 필요"
TABLE = {
    "국도": [(MAYOR, "L-23-2-3"), (MOLIT, "L-23-1-1"), (MOLIT, None), (METRO, "L-23-2-1"), (MOLIT, None)],
    "국도예외": [(MOLIT, None)] * 5,
    "지방도": [(MAYOR, "L-23-2-3"), (GOV, "L-23-1-3"), (GOV, None), N, N],
    "국지도": [N, (GOV, "L-23-1-2"), (GOV, None), (METRO, None), (METRO, None)],
    "특광역시도": [(MAYOR, None, "유력"), N, N, (METRO, "L-23-1-3"), (METRO, None)],
    "시군구도": [(MAYOR, "L-23-1-3"), (MAYOR, None), ("군수", None), ("구청장", None), ("군수", None)],
    "모름": [(MAYOR, None, "유력"), N, N, N, N],
}
cells = 0
for road, row in TABLE.items():
    for region, want in zip(REGIONS, row):
        r = route(dict(facility="보도도로", address=ADDRESS[region], place="도로", road=road))
        cells += 1
        check(r["region"] == region, f"지역 {region}: {r['region']}")
        if want == N:
            check(r["confidence"] == N, f"표 {road}/{region}: 확인 필요여야 함, {r['confidence']}")
            continue
        agency, basis, conf = (*want, "확정")[:3]
        got = r["candidates"][0]
        check(got["agency"] == agency and r["confidence"] == conf, f"표 {road}/{region}: {got['agency']} {r['confidence']}")
        check(basis is None or got["basis"] == basis, f"표 {road}/{region}: 근거 {got['basis']}")


# ── 2. design §3.2 그 밖 ──────────────────────────
def expect(facts, agencies, conf):
    r = route(facts)
    got = [c["agency"] for c in r["candidates"]]
    check(got == agencies and r["confidence"] == conf, f"§3.2 {facts}: {got} {r['confidence']}")


D = ADDRESS["시_동"]
for f in ("가로등", "보도도로", "방치폐기물"):
    expect(dict(facility=f, address=D, place="단지안"), [service.APT], "확정")
for region, agencies in (("시_동", [service.PS, MAYOR]), ("군", [service.PS, "군수"]), ("특광역시_동", [service.PTL, METRO])):
    expect(dict(facility="신호표지", address=ADDRESS[region], place="도로"), agencies, "유력")
expect(dict(facility="전주통신주", owner_tag="누리통신"), ["누리통신"], "유력")
expect(dict(facility="전주통신주"), [], N)
for p in ("도로", "공공장소"):
    expect(dict(facility="방치폐기물", address=D, place=p), [LOCAL], "확정")
expect(dict(facility="방치폐기물", address=D, place="사유지"), ["토지 소유자·점유자", LOCAL], "유력")
expect(dict(facility="가로등", address=D, place="도로"), [MAYOR], "유력")

# ── 3. 기관 이름 (design §2.1) ─────────────────────
NAMES = {
    "시_동": {"시청": MAYOR, "시": MAYOR, "한빛시": MAYOR, "한빛시청": MAYOR, "한빛시장": MAYOR, "시 도로과": MAYOR,
             "한빛시청 교통행정과": MAYOR, "시청 도로관리과": MAYOR, "경기도 한빛시 건설과": MAYOR, "경기도 한빛시청": MAYOR,
             "도청": GOV, "경기도": GOV, "경기도청": GOV, "경기도지사": GOV, "충청북도청": GOV, "경상남도": GOV,
             "경기도 건설본부": GOV, "경찰서": service.PS, "한빛경찰서": service.PS, "경찰서 교통과": service.PS,
             "경기남부경찰청": service.PTL, "국토교통부": MOLIT, "국토부": MOLIT, "의정부국토관리사무소": MOLIT,
             "원주지방국토관리청": MOLIT, "관리사무소": service.APT, "아파트 관리사무실": service.APT, "아파트 관리실": service.APT,
             "관리주체": service.APT, "한국전력공사": "한국전력공사", "도로관리사업소": "도로관리사업소",
             "새솔동 행정복지센터": "새솔동 행정복지센터", "한빛시의회": "한빛시의회"},
    "특광역시_동": {"시청": METRO, "서울특별시": METRO, "서울시청": METRO, "대구광역시 도로과": METRO, "인천광역시장": METRO,
               "구청": "구청장", "다온구청": "구청장", "서울특별시 다온구 청소행정과": "구청장"},
    "군": {"군청": "군수", "가람군": "군수", "가람군수": "군수", "가람군 환경과": "군수"},
}
for region, table in NAMES.items():
    for name, want in table.items():
        got = service.agency(name, region)[0]
        check(got == want, f"이름 '{name}'({region}): {got} ≠ {want}")
names = sum(map(len, NAMES.values()))

# ── 4. 주소를 조금 다르게 적어도 같은 지역 ───────────
for a in ("경기도 한빛시 새솔동, 12", "경기도 한빛시 새솔동12", "경기도 한빛시 새솔로 12 (새솔동)", "한빛시 새솔동 12번지"):
    out = service.call("route_report", dict(facility="보도도로", address=a, place="도로"))
    check(out["result"]["region"] == "시_동", f"주소 '{a}': {out['result']['region']}")

# ── 5. 모든 조합에서 카드가 만들어지고 초안 규칙이 맞는가 ──
DRAFT = {"보완문", "조정요청", "서면접수", "재검토요청", "이송요청"}
count = 0
for fac, addr, place, road, disp, moved, ch, me in itertools.product(
        service.FACILITY, list(ADDRESS.values()) + ["세종특별자치시 한솔동", ""], service.PLACE, ("모름", "지방도", "시군구도"),
        service.DISPOSITION, (False, True), service.CHANNEL, ("시청", "도청", "구청")):
    args = {"facts": dict(facility=fac, address=addr, place=place, road=road),
            "reply": dict(reply_text="회신 문장", quote="회신", from_agency=me, disposition=disp, transferred=moved, channel=ch)}
    out = service.call("judge_reply", args)
    count += 1
    if "error" in out:
        check(False, f"조합 오류 {out} {args}")
        break
    act, md = out["result"]["action"], out["display_markdown"]
    bad = [w for w in ("None", "(가)", "(는)", "모름 (") if w in md]
    if bad or out["key"] not in md or ("복사할 글" in md) != (act in DRAFT):
        check(False, f"카드 {act} {bad} {args}")
        break

card = service.call("route_report", dict(facility="보도도로", address=ADDRESS["특광역시_동"], place="도로", road="지방도"))
check(service.render.ASK["road"] not in card["display_markdown"], "말한 도로 종류를 다시 물음")

# ── 6. 아무 값이나 넣어도 죽지 않는가 ───────────────
rnd = random.Random(0)
JUNK = [None, True, 0, -1, 1.5, "", " ", "모름", "도로", "시청", "x" * 5000, "|<[`", "\n# 제목", [], ["a"], [{}], {}, {"road": []}]


def fuzz(schema, depth=0):
    if depth and rnd.random() < 0.25:
        return rnd.choice(JUNK)
    if schema.get("type") == "object":
        d = {k: fuzz(v, depth + 1) for k, v in schema["properties"].items() if rnd.random() < 0.85}
        if rnd.random() < 0.03:
            d["extra"] = 1
        return d
    if schema.get("type") == "array":
        return [fuzz(schema.get("items", {"type": "string"}), depth + 1) for _ in range(rnd.randrange(4))]
    if "enum" in schema:
        return rnd.choice(schema["enum"])
    if schema.get("type") == "boolean":
        return rnd.random() < 0.5
    return rnd.choice(["회신", "경기도 한빛시 새솔동 1", "시청", "L-TR", "무단 투기"])


runs = 20000
for i in range(runs):
    tool = rnd.choice(server.TOOLS)
    args = fuzz(tool["inputSchema"]) if rnd.random() < 0.97 else rnd.choice(JUNK)
    try:
        reply = server.rpc({"jsonrpc": "2.0", "id": i, "method": "tools/call", "params": {"name": tool["name"], "arguments": args}})
        json.dumps(reply)
    except Exception as e:
        check(False, f"예외 {type(e).__name__} {tool['name']} {str(args)[:300]}")
        break
for msg in (None, [], 1, {}, {"method": 1}, {"method": "tools/call", "id": 1, "params": {"name": []}},
            {"method": "tools/call", "id": 1}, {"method": "initialize", "id": 1, "params": []}):
    try:
        server.rpc(msg)
    except Exception as e:
        check(False, f"rpc {msg}: {type(e).__name__}")

# ── 7. MCP 연결 순서 ──────────────────────────────
init = server.rpc({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18"}})
check(init["result"]["protocolVersion"] == "2025-06-18" and "tools" in init["result"]["capabilities"], "initialize")
check(server.rpc({"jsonrpc": "2.0", "method": "notifications/initialized"}) is None, "initialized 알림")
check(len(server.rpc({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})["result"]["tools"]) == 3, "tools/list")

print(f"규칙표 {cells}칸 · 이름 {names}개 · 조합 {count}건 · 무작위 {runs}건")
for p in problems:
    print("-", p)
assert not problems, f"문제 {len(problems)}건"
print("VERIFY OK")
