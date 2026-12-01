"""카드와 초안 템플릿 (design §4). 문장은 '후보'로만 말하고 책임을 단정하지 않는다 (spec §8)."""
import json
import pathlib
import re
from urllib.parse import quote as urlquote

import engine
from engine import BASIS, RULES

DATA = json.loads((pathlib.Path(__file__).parent / "basis.json").read_text(encoding="utf-8"))
FACILITY = {"가로등": "가로등", "보도도로": "보도·도로", "신호표지": "신호기·안전표지", "전주통신주": "전주·통신주", "방치폐기물": "방치 폐기물"}
REGION = {"시_동": "시의 동 지역", "시_읍면": "시의 읍·면 지역", "군": "군 지역", "특광역시_동": "특별·광역시의 동 지역",
          "특광역시_읍면": "특별·광역시의 읍·면 지역", "특별자치": "특별자치시·도", "모름": "지역 유형을 알 수 없는 곳"}
ASK = {"region": "주소의 동·읍·면", "road": "도로 종류: 국도 · 지방도 · 시·군·구도 (모르면 '모름')",
       "place": "고장 위치: 도로 · 아파트 단지 안 · 개인 땅 · 공공장소",
       "owner_tag": "전주·통신주 표찰의 회사 이름"}
# 설치자는 받는 입력이 없으므로 묻지 않고 확인하라고 안내한다
INSTALLER_NOTE = "설치 기관에 따라 다름 · 표찰·관리번호로 확인"
NO_AGENCY_NOTE = "기관 특정 불가 · 표찰·관리번호 확인 또는 가까운 행정기관에 문의"
TITLE = {"긴급안내": "긴급 안내", "기다림": "처리 대기", "보완문": "보완 제출", "되묻기": "추가 확인", "조정요청": "조정 요청",
         "이송확인": "이송 확인", "서면접수": "서면 접수", "재검토요청": "재검토 요청", "이송요청": "이송 요청"}
EMERGENCY_NOTE = "**먼저 119(화재·구조) · 112(경찰) 신고** · 위험 장소 접근 금지 · 민원 글 미작성"
ROAD_CAVEAT = "예외 가능: 우회국도·지정국도·국가지원지방도, 조례 위임 구간"


def josa(word, with_final, without):
    """받침에 맞는 조사를 붙인다. 괄호 설명은 건너뛰고 마지막 한글을 본다."""
    last = re.findall(r"[가-힣]", re.sub(r"\([^)]*\)\s*$", "", word))
    return word + (with_final if last and (ord(last[-1]) - 0xAC00) % 28 else without)


def mask(s):
    """이름·전화번호·주민번호 형태를 가린다 (FR-11)."""
    s = re.sub(r"(?<!\d)\d{6}[-\s]?[1-8]\d{6}(?!\d)", "[주민번호]", s)
    s = re.sub(r"(?<!\d)(01[016789][-.\s]?\d{3,4}[-.\s]?\d{4}|0\d{1,2}[-.)\s]\s?\d{3,4}[-.\s]\d{4})(?!\d)", "[전화번호]", s)
    # shortcut: 이름은 '담당자: 홍길동', '홍길동 주무관' 꼴만 가린다. 자유 문장 속 이름이 문제가 되면 규칙을 늘린다
    s = re.sub(r"((?:담당자|담당|성명|이름)\s*[:：]\s*)[가-힣]{2,4}", r"\1[이름]", s)
    return re.sub(r"[가-힣]{2,4}(?=\s?주무관)", "[이름]", s)


def clean(s):
    """사용자 입력이 카드 구조(줄, 표, 링크)를 바꾸지 못하게 한다."""
    return re.sub(r"[<>\[\]`|]", " ", " ".join(str(s).split()))


def quoted(s, with_final, without):
    """따옴표로 묶은 말 뒤에 받침에 맞는 조사를 붙인다."""
    return f'"{s}"{josa(s, with_final, without)[len(s):]}'


def local_agency(region):
    """묶음 이름(시장·군수·구청장)을 지역으로 하나 고른다. 모르면 None."""
    return {"군": "군수", "특광역시_읍면": "군수", "특광역시_동": "구청장", "시_동": "시장", "시_읍면": "시장"}.get(region)


def name_of(a, address):
    """규칙 이름 → 주소를 붙인 표시 이름. 예: 시장 → 한빛시장"""
    if a is None:
        return "없음"
    if a == engine.LOCAL:
        a = local_agency(engine.region_of(address)) or a
    t = address.split()
    suffix = {"시장": "시", "군수": "군", "구청장": "구"}.get(a)
    if suffix:
        hit = next((x for x in t if re.fullmatch(r"[가-힣]+" + suffix, x) and not x.endswith(("특별시", "광역시"))), None)
        if hit:
            return clean(hit[:-1] + a)
    if a == "도지사" and t and t[0].endswith("도"):
        return clean(t[0] + "지사")
    return clean(a)


def basis_entry(i):
    name = BASIS[i]
    law = next((k for k in sorted(DATA["laws"], key=len, reverse=True) if name.startswith(k)), None)
    info = DATA["laws"].get(law, {})
    return {"id": i, "name": name, "effective": info.get("effective"), "number": info.get("number"),
            "checked": DATA["checked"] if law else None, "text": DATA["text"].get(i),
            "url": "https://www.law.go.kr/법령/" + urlquote(info.get("full_name", law).replace(" ", "")) if law else None}


def _laws(ids):
    return list(dict.fromkeys(ids))


def _law_lines(ids):
    out = []
    for i in _laws(ids):
        e = basis_entry(i)
        out.append(f"- {e['name']}" + (f" (시행 {e['effective']})" if e["effective"] else ""))
    return out


def _names(cands, address):
    return " 또는 ".join(dict.fromkeys(name_of(c["agency"], address) for c in cands)) or "미정"


def _card(title, to, conf, why, ids, draft=None, caveats=(), extra=(), key="", flips=()):
    out = [f"## {title}", f"**보낼 곳:** {to} · **확신:** {conf}", "", *why]
    if ids:
        out += ["", "**근거 조문**", *_law_lines(ids)]
    out += list(extra)
    if draft:
        out += ["", "**복사할 글** (확인 후 직접 제출)", *("> " + line for line in draft.split("\n"))]
    if flips:
        out += ["", "**결론이 바뀌는 조건**", *(f"- {', '.join(labels)} → {new}" for labels, new in flips)]
    if caveats:
        out += ["", *(f"⚠️ {c}" for c in caveats)]
    return "\n".join(out + ["", f"`기준표 {RULES} · 재현키 {key}`"])


def _on_road(f):
    return f["facility"] in ("보도도로", "가로등") and f["place"] == "도로"


def route_card(f, r, key, flips=()):
    addr, conf = f["address"], r["confidence"]
    if conf == "긴급":
        return _card("긴급 안내", "119·112", conf, [EMERGENCY_NOTE], [], key=key)
    cands = r["candidates"]
    ids = [c["basis"] for c in cands]
    why = [f"{REGION[r['region']]} · {FACILITY[f['facility']]}",
           f"관리 기관 후보: {_names(cands, addr) if cands else '미정'}"]
    if r["region"] == "시_동" and f["road"] == "모름" and f["place"] == "도로" and f["facility"] in ("보도도로", "가로등"):
        why.append("동 지역: 국도·지방도·시도 모두 대개 시장 관리")
    asks = [ASK[a] for a in engine.unanswered(f, r)]  # 이미 말했거나 답해도 같은 값은 묻지 않는다
    extra = ["", "**추가 정보**", *(f"- {a}" for a in asks)] if asks else []
    draft = None
    if cands and conf != "확인 필요":
        to = _names(cands[:1], addr)
        draft = (f"{clean(addr) or '(주소)'}의 {FACILITY[f['facility']]}에 이상이 있어 신고합니다.\n"
                 f"상황: {clean(f['text']) or '(상황을 적어 주세요)'}\n"
                 f"{BASIS[ids[0]]} 등에 따라 {josa(to, '이', '가')} 관리 기관 후보로 보입니다. 현장 확인과 조치를 부탁드립니다.\n"
                 "소관이 아니면 소관 기관으로 이송하고 알려 주시기 바랍니다.")
    caveats = [ROAD_CAVEAT] if _on_road(f) else []
    if "installer" in r["ask"]:
        caveats.append(INSTALLER_NOTE)
    elif not draft and not asks:  # 질문도 글도 없는 막다른 카드를 만들지 않는다
        why.append(NO_AGENCY_NOTE)
    return _card("신고할 곳" if draft else "추가 확인", _names(cands[:1], addr) if draft else "아직 미정",
                 conf, why, ids, draft, caveats, extra, key, flips)


def reply_card(f, reply, history, r, key, flips=()):
    addr, act, after = f["address"], r["action"], r["after"]
    conf, cands = after["confidence"], after["candidates"]
    if act == "긴급안내":
        return _card(TITLE[act], "119·112", conf, [EMERGENCY_NOTE], [], key=key)
    ids = r["basis"]
    me, quote = name_of(reply["from_agency"], addr), clean(reply["quote"])
    to = "없음 (기록만)" if act == "기다림" else "주민 확인" if act == "되묻기" else name_of(r["send_to"], addr) if r["send_to"] else "확인 필요"
    where = f"{clean(addr) or '(주소)'} ({REGION[after['region']]})"
    own_law = BASIS[cands[0]["basis"]] if cands else "관련 조문"
    cand_names = _names(cands, addr)
    steps = [*history, reply]

    why = {
        "기다림": [f"{me}: 처리 답변", "새로 보낼 글 없음"],
        "보완문": [f"{me}: 자료 추가 요청", "같은 기관에 보완 제출"],
        "되묻기": ["회신만으로 소관 여부 불명", "'소관 아님'인지 '처리'인지 확인"],
        "조정요청": ["지목 기관의 소관 부인 또는 이송 반복", "어느 기관인지 단정 없이 조정 요청"],
        "이송확인": [f"{me}: 이송 답변",
                 f"재접수 불필요 · {to} 접수 여부 확인" if r["send_to"] else f"재접수 불필요 · {me}에 이송처 확인"],
        "서면접수": ["전화 답변은 기록 없음", "서면(국민신문고 등) 접수"],
        "재검토요청": [f"관리 기관 후보: {cand_names}", "회신 설명과 대조해 재검토 요청"],
        "이송요청": [f"관리 기관 후보: {cand_names}", f"새 접수 대신 받은 {me}에 이송 요청"],
    }[act]
    known = {**f, **reply["claimed"]}
    road = _on_road(known)
    asks = []
    if act == "되묻기" and reply["disposition"] == "소관아님":  # 소관 아님은 분명하나 맞는 말인지 가릴 값이 모자란다
        why = ["회신 설명의 타당성 미확인", f"후보 갈림: {cand_names}" if len(cands) > 1 else "판단에 필요한 정보 부족"]
        asks = [ASK[a] for a in engine.unanswered(known, after)]

    draft, caveats = None, []
    if act == "이송요청":
        hedge = (f"{own_law}에 따라 {josa(cand_names, '이', '가')} 관리 기관 후보로 보입니다."
                 if cands and conf != "확인 필요" else "어느 기관 소관인지 확인이 필요합니다.")
        draft = (f"접수한 민원이 귀 기관({me})의 소관이 아니라고 회신해 주셨습니다.\n위치: {where}\n{hedge}\n"
                 "민원 처리에 관한 법률 제16조제1항과 같은 법 시행령 제13조에 따라 소관 기관으로 이송하고 이송 사실을 알려 주시기 바랍니다.")
        caveats.append("반복 민원 주의: 정당한 사유 없으면 종결 가능 (민원 처리에 관한 법률 제23조)")
    elif act == "재검토요청":
        again = ("이 구간이 우회국도·지정국도·국가지원지방도 등 예외에 해당하는지, 해당한다면 근거를 알려 주시고, "
                 "아니라면 다시 검토해 주시기 바랍니다." if road else
                 "다시 검토해 주시고, 소관이 아니라고 보신다면 그 근거를 알려 주시기 바랍니다.")
        draft = (f"회신에서 {quoted(quote, '이라고', '라고')} 하셨습니다.\n"
                 f"해당 위치는 {where}이며, {own_law}에 따르면 귀 기관({me})이 관리 기관 후보로 보입니다.\n{again}")
    elif act == "조정요청":
        said = []
        for s in steps:
            if s["disposition"] == "소관아님":
                q = clean(s.get("quote") or "")
                answer = quoted(q, "이라고", "라고") if q else "소관이 아니라고"
                said.append(f"{josa(name_of(s['from_agency'], addr), '은', '는')} {answer} 답했습니다.")
        draft = (f"위치: {where}, 시설: {FACILITY[f['facility']]}\n같은 시설을 두고 받은 답변입니다.\n" + "\n".join(said) +
                 f"\n관련 조문: {', '.join(BASIS[i] for i in _laws(ids))}\n"
                 "어느 기관이 처리할지 정해지지 않아 시설이 그대로 있으니 조정을 요청합니다.")
    elif act == "보완문":
        draft = (f"{me}의 보완 요청(\"{quote}\")에 답합니다.\n위치: {where}\n보완 내용: (사진, 정확한 위치, 발생 시점을 적어 주세요)")
    elif act == "서면접수":
        draft = (f"{me}에 전화로 문의해 {quoted(quote, '이라는', '라는')} 답을 들었습니다.\n위치: {where}\n"
                 f"상황: {clean(f['text']) or '(상황을 적어 주세요)'}\n서면으로 접수하니 처리하거나 소관 기관으로 이송하고 서면으로 알려 주시기 바랍니다.")

    if road and act in ("이송요청", "재검토요청"):
        caveats.insert(0, ROAD_CAVEAT)
    rows = [f"| {n} | {name_of(s['from_agency'], addr)} | {s['disposition']} | {'함' if s['transferred'] else '안 함'} | "
            f"{clean(s.get('quote') or '') or '-'} |" for n, s in enumerate(steps, 1)]
    extra = ["", "**추가 정보**", *(f"- {a}" for a in asks)] if asks else []
    extra += ["", f"**왕복 기록** (이송 {r['transfers']}회)", "| # | 기관 | 답 | 이송 | 근거 문장 |", "|---|---|---|---|---|", *rows]
    return _card(f"{TITLE[act]}", to, conf, why, ids, draft, caveats, extra, key, flips)


def basis_card(entries):
    out = ["## 근거 조문"]
    for e in entries:
        out.append(f"\n**{e['name']}**")
        if e["effective"]:
            out.append(f"시행 {e['effective']} · {e['number']} · 확인 {e['checked']}")
            out.append(e["text"] or "문구 미수록 · 원문 확인")
            out.append(e["url"])
        else:
            out.append("법령 외 확인 항목")
    return "\n".join(out)
