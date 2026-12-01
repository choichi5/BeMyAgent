"""민원 핑퐁 종결자 참조 엔진. spec의 정답(golden)을 만드는 기준 구현이다. 시계·난수·네트워크를 쓰지 않는다."""
import hashlib
import json
import re

RULES = "jurisdiction-rules-2026.12"
BASIS = {
    "L-23-1-1": "도로법 제23조제1항제1호", "L-23-1-2": "도로법 제23조제1항제2호", "L-23-1-3": "도로법 제23조제1항제3호",
    "L-23-2-1": "도로법 제23조제2항제1호", "L-23-2-3": "도로법 제23조제2항제3호",
    "L-LAMP": "도로법 시행령 제3조제4호",
    "L-SIG": "도로교통법 제3조제1항", "L-SIG-D": "도로교통법 시행령 제86조제1항제1호",
    "L-APT": "공동주택관리법 제63조제1항", "L-W-14": "폐기물관리법 제14조제1항", "L-W-8": "폐기물관리법 제8조제3항",
    "L-TR": "민원처리법 제16조제1항", "L-TR-D": "민원처리법 시행령 제13조제3항", "L-TR-E": "민원처리법 시행령 제13조제4항",
    "L-TAG": "시설 표찰(주민 확인)", "L-NONE": "근거 미정(확인 필요)",
}
MAYOR, GOV, MOLIT, METRO = "시장", "도지사", "국토교통부장관", "특별시장·광역시장"
LOCAL = "시장·군수·구청장"
EMERGENCY = ("감전", "불꽃", "스파크", "무너", "붕괴", "땅꺼짐", "싱크홀", "가스 냄새", "쓰러질")
METRO_SHORT = tuple("서울 부산 대구 인천 광주 대전 울산".split())
NOT_TOWN = ("가동", "나동", "상가동", "노면", "도로면")  # 동·면으로 끝나지만 지역 이름이 아닌 말


def region_of(addr):
    """주소 문자열 → 지역 유형. 확실하지 않으면 '모름'."""
    t = addr.split()
    if not t:
        return "모름"
    if "특별자치" in t[0] or t[0] in ("세종", "세종시", "제주", "제주도", "제주시", "서귀포시", "강원", "강원도", "전북", "전라북도"):
        return "특별자치"
    # '가'는 '충무로1가'처럼 숫자가 앞설 때만 지역 이름이다 ('상가', '길가'는 아니다)
    tail = next((x for x in t[1:] if re.fullmatch(r"[가-힣]+\d*(동|읍|면)|[가-힣]+\d+가", x) and x not in NOT_TOWN), None)
    if tail is None:
        return "모름"
    town = "읍면" if tail[-1] in "읍면" else "동"
    if t[0].endswith(("특별시", "광역시")) or t[0] in METRO_SHORT or t[0].removesuffix("시") in METRO_SHORT:
        return "특광역시_" + town
    if any(re.fullmatch(r"[가-힣]+군", x) for x in t[1:]):
        return "군"
    if any(re.fullmatch(r"[가-힣]+시", x) for x in t[:3]):
        return "시_" + town
    return "모름"


ROAD = {
    ("국도", "특광역시_동"): (METRO, "L-23-2-1"), ("국도", "시_동"): (MAYOR, "L-23-2-3"),
    ("국도", "특광역시_읍면"): (MOLIT, "L-23-1-1"), ("국도", "시_읍면"): (MOLIT, "L-23-1-1"), ("국도", "군"): (MOLIT, "L-23-1-1"),
    ("지방도", "시_동"): (MAYOR, "L-23-2-3"), ("지방도", "시_읍면"): (GOV, "L-23-1-3"), ("지방도", "군"): (GOV, "L-23-1-3"),
    ("국지도", "특광역시_동"): (METRO, "L-23-1-2"), ("국지도", "특광역시_읍면"): (METRO, "L-23-1-2"),
    ("국지도", "시_읍면"): (GOV, "L-23-1-2"), ("국지도", "군"): (GOV, "L-23-1-2"),
    ("특광역시도", "특광역시_동"): (METRO, "L-23-1-3"), ("특광역시도", "특광역시_읍면"): (METRO, "L-23-1-3"),
    ("시군구도", "특광역시_동"): ("구청장", "L-23-1-3"), ("시군구도", "특광역시_읍면"): ("군수", "L-23-1-3"),
    ("시군구도", "시_동"): (MAYOR, "L-23-1-3"), ("시군구도", "시_읍면"): (MAYOR, "L-23-1-3"), ("시군구도", "군"): ("군수", "L-23-1-3"),
}
# 도로 종류를 모를 때
UNKNOWN = {
    "시_동": ([(MAYOR, "L-23-2-3")], "유력"),  # 국도·지방도·시도 어느 쪽이어도 시장
    "시_읍면": ([(MAYOR, "L-23-1-3"), (GOV, "L-23-1-3"), (MOLIT, "L-23-1-1")], "확인 필요"),
    "군": ([("군수", "L-23-1-3"), (GOV, "L-23-1-3"), (MOLIT, "L-23-1-1")], "확인 필요"),
    "특광역시_동": ([("구청장", "L-23-1-3"), (METRO, "L-23-1-3")], "확인 필요"),
    "특광역시_읍면": ([("군수", "L-23-1-3"), (METRO, "L-23-1-3"), (MOLIT, "L-23-1-1")], "확인 필요"),
}


def _road(reg, road):
    """도로 시설의 (후보[(기관, 근거)], 확신, 물어볼 것)."""
    if reg == "특별자치":
        return [(LOCAL, "L-NONE")], "확인 필요", ["road"]
    if road == "국도예외":  # 우회국도·지정국도는 제2항 특례에서 빠진다
        return [(MOLIT, "L-23-1-1")], "확정", []
    if reg == "모름":
        return [(LOCAL, "L-NONE")], "확인 필요", ["region"]
    if (road, reg) in ROAD:
        return [ROAD[road, reg]], "확정", []
    if (road, reg) == ("국지도", "시_동"):  # 제1항제2호와 제2항제3호 해석이 갈릴 수 있다
        return [(GOV, "L-23-1-2"), (MAYOR, "L-23-2-3")], "확인 필요", []
    c, conf = UNKNOWN[reg]
    return c, conf, ([] if conf == "유력" else ["road"])


def route(f):
    """사실(dict) → 관리 기관 후보. f: facility, address, place, road, owner_tag, text"""
    reg = region_of(f.get("address", ""))
    fac, place, road = f["facility"], f.get("place", "모름"), f.get("road", "모름")
    hit = [w for w in EMERGENCY if w in f.get("text", "")]
    c, conf, ask = [], "확인 필요", []
    if hit:
        conf = "긴급"
    elif fac == "전주통신주":
        tag = f.get("owner_tag", "모름")
        if tag in ("모름", "없음"):
            ask = ["owner_tag"]
        else:
            c, conf = [(tag, "L-TAG")], "유력"
    elif place == "모름":
        ask = ["place"]
    elif place == "단지안" and fac != "신호표지":
        c, conf = [("공동주택 관리주체(관리사무소)", "L-APT")], "확정"
    elif fac in ("가로등", "보도도로"):
        if place == "도로":
            c, conf, ask = _road(reg, road)
            if fac == "가로등":  # 도로관리청이 '설치한' 가로등만 도로의 부속물이다
                conf, ask = ("유력" if conf == "확정" else conf), ask + ["installer"]
        else:
            c, ask = [("토지 소유자·관리자", "L-NONE")], ["place"]
    elif fac == "신호표지":
        if place != "도로":
            c, ask = [("시설 설치자", "L-NONE")], ["installer"]
        elif reg.startswith("특광역시"):
            c, conf = [("시·도경찰청장(위임)", "L-SIG-D"), (METRO, "L-SIG")], "유력"
        elif reg in ("시_동", "시_읍면", "군"):
            c, conf = [("경찰서장(위탁)", "L-SIG-D"), ("군수" if reg == "군" else MAYOR, "L-SIG")], "유력"
        else:
            ask = ["region"]
    elif place == "사유지":  # 방치폐기물
        c, conf = [("토지 소유자·점유자", "L-W-8"), (LOCAL, "L-W-8")], "유력"
    else:
        c, conf = [(LOCAL, "L-W-14")], "확정"
    return {"region": reg, "candidates": [{"agency": a, "basis": b} for a, b in c], "confidence": conf, "ask": ask, "emergency": hit}


def unanswered(f, r):
    """주민이 아직 답하지 않았고, 답하면 결과가 달라질 수 있는 항목. installer는 받는 입력이 없어 뺀다."""
    # 특별자치시·도는 주소(region)나 도로 종류(road)를 더 알아도 결과가 같다
    return [a for a in r["ask"]
            if not (r["region"] == "특별자치" and a in ("region", "road"))
            and (a == "region" or (a != "installer" and f.get(a, "모름") == "모름"))]


def judge_reply(f, r, history=()):
    """기관 회신 → 다음 행동.
    r: reply_text, quote, from_agency, disposition(처리|보류|소관아님|불명), transferred, named_agency, channel(전자|서면|전화), claimed
    history: [{from_agency, disposition, transferred}] 지금까지의 왕복 기록"""
    if not r["quote"] or r["quote"] not in r["reply_text"]:
        return {"error": "QUOTE_NOT_FOUND"}  # LLM이 회신에 없는 말을 근거로 삼는 것을 막는다
    before = route(f)
    after = route({**f, **r.get("claimed", {})})
    steps = list(history) + [r]
    transfers = sum(bool(s.get("transferred")) for s in steps)
    said_no = {s["from_agency"] for s in steps if s["disposition"] == "소관아님"}
    top = after["candidates"][0]["agency"] if after["candidates"] else None
    basis = [c["basis"] for c in after["candidates"]]
    me, named = r["from_agency"], r.get("named_agency")
    if after["confidence"] == "긴급":
        action, to = "긴급안내", "119·112"
    elif r["disposition"] == "처리":
        action, to = "기다림", None  # 보낼 글이 없으니 보낼 곳도 없다
    elif r["disposition"] == "보류":
        action, to = "보완문", me
    elif r["disposition"] != "소관아님":
        action, to = "되묻기", None
    elif transfers > 3 or named in said_no - {me}:
        action, to = "조정요청", "국민권익위원회(고충민원)"
    elif r.get("transferred"):
        action, to = "이송확인", named
    elif r["channel"] == "전화":
        action, to = "서면접수", me
    elif top == me and after["confidence"] != "확인 필요":
        action, to = "재검토요청", me
    elif after["confidence"] == "확인 필요" and unanswered({**f, **r.get("claimed", {})}, after):
        action, to = "되묻기", None
    else:
        action, to = "이송요청", me
        basis = basis + ["L-TR", "L-TR-E" if r["channel"] == "전자" else "L-TR-D"]
    return {"before": before, "after": after, "action": action, "send_to": to, "basis": basis,
            "transfers": transfers, "said_no": sorted(said_no)}


def key(out):
    s = json.dumps({"rules": RULES, "out": out}, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(s.encode()).hexdigest()[:8]
