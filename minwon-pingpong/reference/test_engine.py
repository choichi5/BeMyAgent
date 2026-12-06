"""실행: python test_engine.py   (golden.json을 다시 쓸 때만 --write)"""
import json
import pathlib
import sys

from engine import BASIS, judge_reply, key, region_of, route

DONG, MYEON = "경기도 한빛시 새솔동 12", "경기도 한빛시 솔내면 34"  # 가상의 시
NO = "해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다."


def walk(a, **kw):
    return dict(facility="보도도로", address=a, place="도로", **kw)


def city(**kw):
    return dict(reply_text=NO, quote="우리 시 소관이 아니므로", from_agency="시장", disposition="소관아님",
                transferred=False, named_agency="도지사", channel="전자", claimed={"road": "지방도"}) | kw


LIGHT = dict(facility="신호표지", address=DONG, place="도로")
POLICE = dict(from_agency="경찰서장(위탁)", disposition="소관아님", transferred=True, named_agency="시장", channel="전자")
CITY2 = dict(reply_text="신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.", quote="경찰서 위탁 사무이므로",
             from_agency="시장", disposition="소관아님", transferred=False, named_agency="경찰서장(위탁)", channel="전자")

res = {
    "S1": route(walk(DONG)),
    "S2-가": judge_reply(walk(MYEON), city()),
    "S2-나": judge_reply(walk(DONG), city()),
    "S3": judge_reply(LIGHT, CITY2, [POLICE]),
    "S4-긴급": route(walk(DONG, text="보도가 무너져서 구멍이 났어요")),
}
out = {k: {"result": v, "key": key(v)} for k, v in res.items()}

assert res["S1"]["candidates"] == [{"agency": "시장", "basis": "L-23-2-3"}] and res["S1"]["confidence"] == "유력"
assert res["S2-가"]["action"] == "이송요청" and res["S2-가"]["after"]["candidates"][0]["agency"] == "도지사"
assert res["S2-나"]["action"] == "재검토요청" and res["S2-나"]["basis"] == ["L-23-2-3"]
assert res["S3"]["action"] == "조정요청" and res["S3"]["said_no"] == ["경찰서장(위탁)", "시장"]
assert res["S4-긴급"]["confidence"] == "긴급" and not res["S4-긴급"]["candidates"]
assert judge_reply(walk(DONG), city(quote="없는 말")) == {"error": "QUOTE_NOT_FOUND"}
assert judge_reply(walk(MYEON), city(channel="전화"))["action"] == "서면접수"
assert judge_reply(walk(MYEON), city(transferred=True))["action"] == "이송확인"
assert judge_reply(walk(MYEON), city(), [dict(from_agency="x", disposition="불명", transferred=True)] * 4)["action"] == "조정요청"
assert judge_reply(walk(DONG), city(claimed={"road": "국도예외"}))["action"] == "이송요청"
assert judge_reply(walk(DONG), city(disposition="처리"))["action"] == "기다림"
assert judge_reply(walk(DONG), city(disposition="처리"))["send_to"] is None
# 확신이 모자라면 재검토를 요청하지 않는다: 물을 것이 있으면 되묻고, 없으면 단정하지 않는 이송 요청
assert judge_reply(walk(MYEON), city(claimed={}))["action"] == "되묻기"
assert judge_reply(walk(DONG), city(claimed={"road": "국지도"}, from_agency="도지사", named_agency=None))["action"] == "이송요청"
assert judge_reply(walk("세종특별자치시 한솔동 1"), city(claimed={}))["action"] == "이송요청"  # 도로 종류를 알아도 결과가 같다
assert judge_reply(walk(DONG), city(disposition="보류"))["action"] == "보완문"
assert judge_reply(walk(DONG), city(disposition="불명"))["action"] == "되묻기"

for a, want in {DONG: "시_동", MYEON: "시_읍면", "충청남도 가람군 나루읍": "군", "서울특별시 다온구 하늘1동": "특광역시_동",
                "기장군 철마면": "모름", "홍천군 홍천읍": "모름",
                "경기도 한빛시 달빛구 별내동": "시_동", "인천광역시 바다군 섬면": "특광역시_읍면", "부산 다온구 하늘동": "특광역시_동",
                "강원특별자치도 푸른시 물빛동": "특별자치", "경기도 한빛시 새솔로 12": "모름", "": "모름",
                "경기도 광주시 새솔동": "시_동"}.items():
    assert region_of(a) == want, (a, region_of(a), want)

# 상위 시·도를 생략한 군은 광역시·특별자치도 소속일 수 있어 일반 도의 군으로 확정하지 않는다.
for a in ("기장군 철마면", "홍천군 홍천읍"):
    result = route(walk(a, road="국지도"))
    assert result["confidence"] == "확인 필요" and result["ask"] == ["region"]

n = 0  # 어떤 조합도 예외 없이 후보나 질문을 낸다
for fac in ("가로등", "보도도로", "신호표지", "전주통신주", "방치폐기물"):
    for a in (DONG, MYEON, "충남 가람군 나루읍", "서울 다온구 하늘동", "인천 바다군 섬면", "세종특별자치시 한솔동", ""):
        for p in ("도로", "단지안", "사유지", "공공장소", "모름"):
            for rd in ("국도", "국도예외", "지방도", "국지도", "특광역시도", "시군구도", "모름"):
                x = route(dict(facility=fac, address=a, place=p, road=rd))
                assert x["candidates"] or x["ask"], (fac, a, p, rd)
                assert all(c["basis"] in BASIS for c in x["candidates"])
                assert not (x["confidence"] == "확정" and x["ask"])
                n += 1

p = pathlib.Path(__file__).with_name("golden.json")
if "--write" in sys.argv:
    p.write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
assert json.loads(p.read_text(encoding="utf-8")) == out
print("OK", n, "조합", {k: v["key"] for k, v in out.items()})
