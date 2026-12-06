"""도구 4개: 기존 시설 판정 3개와 별도 생활민원 접수 준비.

판정 규칙의 본체는 reference/engine.py다. 여기서도 결과를 두 가지 바꾼다(judge_reply 끝):
묶음 이름(시장·군수·구청장)이 답한 기관이면 재검토 요청으로, 모르는 기관 이름이면 확신 한 단계 낮춤.
그래서 판정을 옮길 때는 engine.py, service.py, render.py, basis.json을 함께 옮긴다.
"""
import json
import pathlib
import re
import sys

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, str(HERE.parent / "reference"))
import engine  # noqa: E402
from engine import GOV, LOCAL, MAYOR, METRO, METRO_SHORT, MOLIT  # noqa: E402

import render  # noqa: E402
import petition  # noqa: E402

FACILITY = ("가로등", "보도도로", "신호표지", "전주통신주", "방치폐기물")
PLACE = ("도로", "단지안", "사유지", "공공장소", "모름")
ROAD = ("국도", "국도예외", "지방도", "국지도", "특광역시도", "시군구도", "모름")
DISPOSITION = ("처리", "보류", "소관아님", "불명")
CHANNEL = ("전자", "서면", "전화")
MAX_REPLY = 4000

APT, PS, PTL = "공동주택 관리주체(관리사무소)", "경찰서장(위탁)", "시·도경찰청장(위임)"
CANON = {MAYOR, GOV, MOLIT, METRO, LOCAL, APT, PS, PTL, "군수", "구청장"}
PROVINCE = {"경기": "경기", "강원": "강원", "제주": "제주",
            "충청북": "충북", "충북": "충북", "충청남": "충남", "충남": "충남",
            "전라북": "전북", "전북": "전북", "전라남": "전남", "전남": "전남",
            "경상북": "경북", "경북": "경북", "경상남": "경남", "경남": "경남"}


class ToolError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code


def _elsewhere(w, suffix, address):
    """'서해시청'처럼 주소의 시·군·구와 다른 곳을 가리키는 이름인가."""
    stem = re.sub(r"(특례)?(시청|시장|군청|군수|구청장|구청|시|군|구)$", "", w)
    here = [x for x in address.split()[:3] if re.fullmatch(r"[가-힣]+" + suffix, x) and not x.endswith(("특별시", "광역시"))]
    return stem not in ("", "우리", "해당", "관할", "담당") and bool(here) and stem + suffix not in here


def _province(word):
    return PROVINCE.get(re.sub(r"(특별자치)?도(청|지사)?$", "", word))


def _jurisdiction(word, region):
    """기관과 주소에 명시된 지역만 대조한다. 부서 이름에서 지역을 추측하지 않는다."""
    province = _province(word)
    if province:
        return "시도", province
    stem = re.sub(r"(특별시|광역시|시)(청|장)?$", "", word)
    if stem in METRO_SHORT and not (stem == "광주" and region.startswith("시_") and "광역시" not in word):
        return "시도", stem
    match = re.fullmatch(r"([가-힣]*?)(?:특례)?(시|군|구)(?:청장|청|장|수)?", word)
    if match and match[1] not in ("", "우리", "해당", "관할", "담당"):
        return match[2], match[1]
    return None


def agency(name, region, address=""):
    """회신에 적힌 이름 → (규칙 이름, 알아봤는가). design §2.1"""
    s = name.replace(" ", "")
    if s in CANON:
        return s, True
    text = re.sub(r"[()]", " ", name)
    s = text.replace(" ", "")
    here = dict(area for word in address.split()[:3] if (area := _jurisdiction(word, region)))
    named = [area for word in text.split() if (area := _jurisdiction(word, region))]
    for kind, value in named:
        if ((kind in here and value != here[kind])
                or (kind == "군" and "시" in here) or (kind == "시" and "군" in here)
                or (kind == "시" and region.startswith("특광역시"))
                or (kind == "시도" and value in METRO_SHORT and region.startswith("시_"))):
            return name.strip(), False
    if re.search(r"(공단|공사)(\s|$|관리)", text):
        return name.strip(), False
    # 명시된 시·군·구·도청의 부서가 '관리실', '경찰협력팀' 때문에 다른 기관으로 바뀌지 않는다.
    if not re.search(r"시청|시장|군청|군수|구청|도청|도지사", s):
        for pattern, canon in ((r"국토교통부|국토부|국토관리사무소|국토관리청", MOLIT),
                               (r"관리사무소|관리사무실|관리주체|관리실", APT),
                               (r"경찰청(?:장)?", PTL), (r"경찰서(?:장)?", PS)):
            if canon == APT and (re.search(r"도로|공원|하천", s)
                                 or (named and not re.search(r"아파트|공동주택|단지", s))):
                continue
            if any(re.search("(?:" + pattern + ")$", w) for w in text.split()):
                return canon, True
    for w in reversed(text.split()):  # 뒤에 오는 말이 더 좁은 기관이다
        stem = re.sub(r"(특별시|광역시|시)(청|장)?$", "", w)
        gyeonggi_gwangju = stem == "광주" and region.startswith("시_")
        if re.search(r"(특별시|광역시)(청|장)?$", w) or (stem != w and stem in METRO_SHORT and not gyeonggi_gwangju):
            return METRO, True
        for pattern, suffix, canon in ((r"구(청|청장)?$", "구", "구청장"), (r"군(청|수)?$", "군", "군수"),
                                       (r"시(청|장)?$", "시", METRO if region.startswith("특광역시") else MAYOR)):
            if re.search(pattern, w):
                if canon != METRO and _elsewhere(w, suffix, address):
                    return name.strip(), False
                return canon, True
        if w.endswith(("도청", "도지사")) or (w.endswith("도") and _province(w)):
            return GOV, True
    return name.strip(), False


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
    if v is None or (isinstance(v, str) and not v.strip()):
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
    """'새솔동, 12', '새솔동12', '(새솔동)'도 같은 주소로 읽고, 번지 뒤의 '앞 도로' 같은 말은 뗀다."""
    s = " ".join(re.sub(r"[,()]", " ", s).split())
    s = re.sub(r"([가-힣]+\d*(?:동|읍|면))(?=\d)", r"\1 ", s)
    return re.sub(r"(\d+(?:-\d+)?(?:번지)?)(?:\s*(?:앞|옆|근처|부근|인근|길가|도로변|도로|인도|보도))+(?:의)?$", r"\1", s)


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


ROAD_LABEL = {"국도": "국도", "국도예외": "우회국도·지정국도", "지방도": "지방도", "국지도": "국가지원지방도",
              "특광역시도": "특별·광역시도", "시군구도": "시·군·구도"}


def _flips(known, outcome):
    """도로 시설에서 주소(동↔읍·면)나 도로 종류가 달랐다면 결론이 바뀌는 경우: [(조건들, 바뀐 결론)].

    outcome(바꿀 값) → 결론 이름. 판정 결과와 재현키에는 넣지 않고 카드에만 보여 준다."""
    if not render._on_road(known):
        return []
    region, base, found = engine.region_of(known["address"]), outcome({}), {}
    tries = []
    if region.startswith("시_"):
        other, town = ("읍·면 지역", "면") if region == "시_동" else ("동 지역", "동")
        moved = re.sub(r"([가-힣]+)\d*(?:동|읍|면|\d가)(?=\s|$)", lambda m: m[1] + town, known["address"], count=1)
        tries.append((other, {"address": moved}))
    tries += [(label, {"road": road}) for road, label in ROAD_LABEL.items()
              if road != known["road"] and (road != "특광역시도" or region.startswith("특광역시"))]
    for label, patch in tries:
        new = outcome(patch)
        if new != base:
            found.setdefault(new, []).append(label)
    return [(labels, new) for new, labels in found.items()]


def route_report(args):
    f = _facts(args)
    result = engine.route(f)

    def outcome(patch):
        r = engine.route({**f, **patch})
        return "확인 필요" if r["confidence"] == "확인 필요" else render._names(r["candidates"][:1], f["address"])

    flips = _flips(f, outcome) if result["confidence"] != "긴급" else []
    return _done(result, render.route_card(f, result, engine.key(result), flips))


def judge_reply(args):
    _obj(args, "arguments", ("facts", "reply", "history"))
    f = _facts(args.get("facts"))
    region = engine.region_of(f["address"])
    d = _obj(args.get("reply"), "reply",
             ("reply_text", "quote", "from_agency", "disposition", "transferred", "named_agency", "channel", "claimed"))
    me, known = agency(_str(d, "from_agency", 100), region, f["address"])
    named = _str(d, "named_agency", 100, "")
    reply = {"reply_text": _str(d, "reply_text", MAX_REPLY), "quote": _str(d, "quote", MAX_REPLY, ""),
             "from_agency": me, "disposition": _enum(d, "disposition", DISPOSITION),
             "transferred": _bool(d, "transferred"), "named_agency": agency(named, region, f["address"])[0] if named else None,
             "channel": _enum(d, "channel", CHANNEL), "claimed": _claimed(d.get("claimed") or {})}
    raw = args.get("history") or []
    if not isinstance(raw, list) or len(raw) > 20:
        raise ToolError("BAD_INPUT", "history: 20건 이하의 목록이어야 합니다")
    history = []
    for h in raw:
        # named_agency, channel, quote는 판정에 쓰지 않고 왕복 기록 표시에만 쓴다
        _obj(h, "history", ("from_agency", "disposition", "transferred", "named_agency", "channel", "quote"))
        history.append({"from_agency": agency(_str(h, "from_agency", 100), region, f["address"])[0],
                        "disposition": _enum(h, "disposition", DISPOSITION), "transferred": _bool(h, "transferred"),
                        "quote": _str(h, "quote", MAX_REPLY, "")})

    result = _judge(f, reply, history, known)

    def outcome(patch):
        # claimed에 address를 넣어도 되는 것은 엔진이 claimed를 facts 위에 덮기 때문이다
        r = _judge(f, {**reply, "claimed": {**reply["claimed"], **patch}}, history, known)
        return render.TITLE[r["action"]] + (" (확인 필요)" if r["action"] == "이송요청" and r["after"]["confidence"] == "확인 필요" else "")

    flips = _flips({**f, **reply["claimed"]}, outcome)
    return _done(result, render.reply_card(f, reply, history, result, engine.key(result), flips))


def _judge(f, reply, history, known):
    """엔진 판정 + 보정 두 가지."""
    result, me = engine.judge_reply(f, reply, history), reply["from_agency"]
    if "error" in result:
        raise ToolError(result["error"], "근거 문장이 회신 원문에 글자 그대로 없습니다")
    after = result["after"]
    top = after["candidates"][0]["agency"] if after["candidates"] else None
    if (result["action"] == "이송요청" and after["confidence"] != "확인 필요" and top == LOCAL
            and me == render.local_agency(after["region"])):
        result["action"] = "재검토요청"
        result["basis"] = [c["basis"] for c in after["candidates"]]
    # 모르는 기관 이름이면 확신을 한 단계 낮춘다. 후보와 글자가 같으면(표찰의 회사) 아는 이름이다
    if not known and me != top:
        after["confidence"] = {"확정": "유력", "유력": "확인 필요"}.get(after["confidence"], after["confidence"])
    return result


def get_basis(args):
    _obj(args, "arguments", ("basis_ids",))
    ids = args.get("basis_ids")
    if not isinstance(ids, list) or not 0 < len(ids) <= 20 or not all(isinstance(i, str) for i in ids):
        raise ToolError("BAD_INPUT", "basis_ids: 1~20개의 근거 ID 목록이어야 합니다")
    # 카드에는 ID가 없으므로 카드에 적힌 조문 이름('- 도로법 …호 (시행 …)')도 받는다
    by_name = {name: i for i, name in engine.BASIS.items()}
    ids = [by_name.get(re.sub(r"^-\s*|\s*\(시행.*\)$", "", i.strip()), i) for i in ids]
    unknown = [i for i in ids if i not in engine.BASIS]
    if unknown:
        raise ToolError("BAD_ENUM", f"basis_ids: 없는 ID {unknown}")
    entries = [render.basis_entry(i) for i in ids]
    return {"result": entries, "key": engine.key(entries), "display_markdown": render.basis_card(entries)}


def _petition_text(d, name, limit=200, required=False):
    if name in d and not isinstance(d[name], str):
        raise ToolError("BAD_INPUT", f"{name}: 문자열이어야 합니다")
    return _str(d, name, limit, None if required else "").strip()


def _petition_step(d, current=False):
    fields = ("from_agency", "disposition", "transferred", "named_agency", "channel", "quote")
    _obj(d, "reply" if current else "history", (*fields, "reply_text") if current else fields)
    out = {"from_agency": _petition_text(d, "from_agency", 100, True),
           "disposition": _enum(d, "disposition", DISPOSITION), "transferred": _bool(d, "transferred"),
           "named_agency": _petition_text(d, "named_agency", 100),
           "channel": _enum(d, "channel", CHANNEL) if "channel" in d else "전자"}
    # 인용은 가림·공백 정리보다 먼저 원문과 대조한다.
    if current:
        out["reply_text"] = _str(d, "reply_text", MAX_REPLY)
        if "quote" in d and not isinstance(d["quote"], str):
            raise ToolError("BAD_INPUT", "quote: 문자열이어야 합니다")
        quote = d.get("quote", out["reply_text"])
        if len(quote) > MAX_REPLY:
            raise ToolError("TOO_LONG", f"quote: {MAX_REPLY}자를 넘습니다")
        if not quote.strip() or quote not in out["reply_text"]:
            raise ToolError("QUOTE_NOT_FOUND", "근거 문장이 회신 원문에 글자 그대로 없습니다")
        out["quote"] = quote
    else:
        out["quote"] = _petition_text(d, "quote", MAX_REPLY)
    return out


def prepare_petition(args):
    _obj(args, "arguments", ("text", "address", "occurred_at", "requested_action", "immediate_danger", "reply", "history"))
    facts = {"text": _petition_text(args, "text", MAX_REPLY, True),
             "address": _petition_text(args, "address"), "occurred_at": _petition_text(args, "occurred_at", 100),
             "requested_action": _petition_text(args, "requested_action", 1000)}
    danger = _bool(args, "immediate_danger") if "immediate_danger" in args else False
    if danger:
        return petition.prepare(facts, True, None, [])
    reply = _petition_step(args["reply"], current=True) if "reply" in args else None
    raw = args.get("history", [])
    if not isinstance(raw, list) or len(raw) > 20:
        raise ToolError("BAD_INPUT", "history: 20건 이하의 목록이어야 합니다")
    history = [_petition_step(step) for step in raw]
    if history and reply is None:
        raise ToolError("BAD_INPUT", "history: 최신 회신을 reply에 함께 넣어 주세요")
    return petition.prepare(facts, danger, reply, history)


TOOLS = {"route_report": route_report, "judge_reply": judge_reply, "get_basis": get_basis,
         "prepare_petition": prepare_petition}


def call(name, args):
    """항상 dict를 돌려준다. 잘못된 입력은 {"error", "message"}."""
    try:
        if not isinstance(args, dict):
            raise ToolError("BAD_INPUT", "arguments: 객체여야 합니다")
        return TOOLS[name](args)
    except ToolError as e:
        return {"error": e.code, "message": str(e)}
