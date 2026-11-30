"""도구 3개: 입력 검증 → 기관 이름 통일 → 참조 엔진 → 카드. 판정 규칙은 reference/engine.py만 가진다."""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "reference"))
import engine  # noqa: E402
from engine import GOV, LOCAL, MAYOR, METRO, METRO_SHORT, MOLIT  # noqa: E402

import render  # noqa: E402

FACILITY = ("가로등", "보도도로", "신호표지", "전주통신주", "방치폐기물")
PLACE = ("도로", "단지안", "사유지", "공공장소", "모름")
ROAD = ("국도", "국도예외", "지방도", "국지도", "특광역시도", "시군구도", "모름")
DISPOSITION = ("처리", "보류", "소관아님", "불명")
CHANNEL = ("전자", "서면", "전화")
MAX_REPLY = 4000

APT, PS, PTL = "공동주택 관리주체(관리사무소)", "경찰서장(위탁)", "시·도경찰청장(위임)"
CANON = {MAYOR, GOV, MOLIT, METRO, LOCAL, APT, PS, PTL, "군수", "구청장"}
RULES = json.loads((HERE / "basis.json").read_text(encoding="utf-8"))


class ToolError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def agency(name, region):
    """회신에 적힌 이름 → (규칙 이름, 알아봤는가). design §2.1"""
    s = name.replace(" ", "")
    if s in CANON:
        return s, True
    for words, canon in ((("국토교통부", "국토부", "국토관리"), MOLIT), (("관리사무", "관리주체", "관리실"), APT),
                         (("경찰청",), PTL), (("경찰",), PS)):
        if any(w in s for w in words):
            return canon, True
    for w in reversed(name.split()):  # 뒤에 오는 말이 더 좁은 기관이다
        stem = re.sub(r"(특별시|광역시|시)(청|장)?$", "", w)
        if re.search(r"(특별시|광역시)(청|장)?$", w) or (stem != w and stem in METRO_SHORT):
            return METRO, True
        if re.search(r"구(청|청장)?$", w):
            return "구청장", True
        if re.search(r"군(청|수)?$", w):
            return "군수", True
        if re.search(r"시(청|장)?$", w):
            return (METRO if region.startswith("특광역시") else MAYOR), True
        if re.fullmatch(r".*(도청|도지사)|(경기|충청[남북]|전라남|경상[남북])도", w):
            return GOV, True
    return name.strip(), False


def local_agency(region):
    """묶음 이름(시장·군수·구청장)을 주소로 하나 고른다. 모르면 None."""
    return {"군": "군수", "특광역시_읍면": "군수", "특광역시_동": "구청장", "시_동": MAYOR, "시_읍면": MAYOR}.get(region)


# ── 입력 검증 ────────────────────────────────────
def _obj(v, name, allowed):
    if not isinstance(v, dict):
        raise ToolError("BAD_INPUT", f"{name}: 객체여야 합니다")
    extra = sorted(set(v) - set(allowed))
    if extra:
        raise ToolError("BAD_INPUT", f"{name}: 알 수 없는 항목 {extra}")
    return v


def _str(d, k, limit=200, default=None):
    v = d.get(k)
    if v is None or v == "":
        if default is None:
            raise ToolError("BAD_INPUT", f"{k}: 값이 필요합니다")
        return default
    if not isinstance(v, str):
        raise ToolError("BAD_INPUT", f"{k}: 문자열이어야 합니다")
    if len(v) > limit:
        raise ToolError("TOO_LONG", f"{k}: {limit}자를 넘습니다. 필요한 부분만 보내 주세요")
    return v


def _enum(d, k, values, default=None):
    v = _str(d, k, default=default)
    if v not in values:
        raise ToolError("BAD_ENUM", f"{k}: {', '.join(values)} 중 하나여야 합니다")
    return v


def _bool(d, k):
    v = d.get(k)
    if not isinstance(v, bool):
        raise ToolError("BAD_INPUT", f"{k}: true 또는 false여야 합니다")
    return v


def _address(s):
    """'새솔동, 12', '새솔동12', '(새솔동)'도 같은 주소로 읽는다."""
    s = " ".join(re.sub(r"[,()]", " ", s).split())
    return re.sub(r"([가-힣]+\d*(?:동|읍|면))(?=\d)", r"\1 ", s)


def _facts(d):
    _obj(d, "facts", ("facility", "address", "place", "road", "owner_tag", "text"))
    return {"facility": _enum(d, "facility", FACILITY), "address": _address(_str(d, "address", default="")),
            "place": _enum(d, "place", PLACE, "모름"), "road": _enum(d, "road", ROAD, "모름"),
            "owner_tag": _str(d, "owner_tag", 50, "모름"), "text": _str(d, "text", MAX_REPLY, "")}


def _claimed(d):
    _obj(d, "claimed", ("road", "place", "owner_tag"))
    out = {}
    if "road" in d:
        out["road"] = _enum(d, "road", ROAD, "모름")
    if "place" in d:
        out["place"] = _enum(d, "place", PLACE, "모름")
    if "owner_tag" in d:
        out["owner_tag"] = _str(d, "owner_tag", 50, "모름")
    return {k: v for k, v in out.items() if v != "모름"}  # '모름'이 이미 아는 값을 덮지 않게


# ── 도구 ─────────────────────────────────────────
def _done(result, markdown):
    return {"result": result, "key": engine.key(result), "display_markdown": render.mask(markdown)}


def route_report(args):
    f = _facts(args)
    result = engine.route(f)
    return _done(result, render.route_card(f, result, engine.key(result)))


def judge_reply(args):
    _obj(args, "arguments", ("facts", "reply", "history"))
    f = _facts(args.get("facts"))
    region = engine.region_of(f["address"])
    d = _obj(args.get("reply"), "reply",
             ("reply_text", "quote", "from_agency", "disposition", "transferred", "named_agency", "channel", "claimed"))
    me, known = agency(_str(d, "from_agency", 100), region)
    named = _str(d, "named_agency", 100, "")
    reply = {"reply_text": _str(d, "reply_text", MAX_REPLY), "quote": _str(d, "quote", MAX_REPLY, ""),
             "from_agency": me, "disposition": _enum(d, "disposition", DISPOSITION),
             "transferred": _bool(d, "transferred"), "named_agency": agency(named, region)[0] if named else None,
             "channel": _enum(d, "channel", CHANNEL), "claimed": _claimed(d.get("claimed") or {})}
    raw = args.get("history") or []
    if not isinstance(raw, list) or len(raw) > 20:
        raise ToolError("BAD_INPUT", "history: 20건 이하의 목록이어야 합니다")
    history = []
    for h in raw:
        # named_agency, channel, quote는 판정에 쓰지 않고 왕복 기록 표시에만 쓴다
        _obj(h, "history", ("from_agency", "disposition", "transferred", "named_agency", "channel", "quote"))
        history.append({"from_agency": agency(_str(h, "from_agency", 100), region)[0],
                        "disposition": _enum(h, "disposition", DISPOSITION), "transferred": _bool(h, "transferred"),
                        "quote": _str(h, "quote", MAX_REPLY, "")})

    result = engine.judge_reply(f, reply, history)
    if "error" in result:
        raise ToolError(result["error"], "근거 문장이 회신 원문에 글자 그대로 없습니다")
    after = result["after"]
    top = after["candidates"][0]["agency"] if after["candidates"] else None
    if result["action"] == "이송요청" and top == LOCAL and me == local_agency(after["region"]):
        result["action"] = "재검토요청"
        result["basis"] = [c["basis"] for c in after["candidates"]]
    if not known:  # 모르는 기관 이름이면 확신을 한 단계 낮춘다
        after["confidence"] = {"확정": "유력", "유력": "확인 필요"}.get(after["confidence"], after["confidence"])
    return _done(result, render.reply_card(f, reply, history, result, engine.key(result)))


def get_basis(args):
    _obj(args, "arguments", ("basis_ids",))
    ids = args.get("basis_ids")
    if not isinstance(ids, list) or not 0 < len(ids) <= 20 or not all(isinstance(i, str) for i in ids):
        raise ToolError("BAD_INPUT", "basis_ids: 1~20개의 근거 ID 목록이어야 합니다")
    unknown = [i for i in ids if i not in engine.BASIS]
    if unknown:
        raise ToolError("BAD_ENUM", f"basis_ids: 없는 ID {unknown}")
    entries = [render.basis_entry(i) for i in ids]
    return {"result": entries, "key": engine.key(entries), "display_markdown": render.basis_card(entries)}


TOOLS = {"route_report": route_report, "judge_reply": judge_reply, "get_basis": get_basis}


def call(name, args):
    """항상 dict를 돌려준다. 잘못된 입력은 {"error", "message"}."""
    try:
        if not isinstance(args, dict):
            raise ToolError("BAD_INPUT", "arguments: 객체여야 합니다")
        return TOOLS[name](args)
    except ToolError as e:
        return {"error": e.code, "message": str(e)}
