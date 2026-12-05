"""빌더 공급자 Endpoint 검사. 기본 실행은 호출하지 않으며 --case로 실행한다.

키는 BUILDER_API_KEY, 전체 실행 URL은 BUILDER_ENDPOINT 환경변수에서만 읽는다.
--self-test는 가짜 응답 검사, --list는 제안서 시나리오 목록이다.
"""
import argparse
import http.client
import json
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import service
from llm_eval import scenarios


class EvalError(Exception):
    """응답 본문·주소·키를 포함하지 않는 검사 오류."""


def cases():
    """입력 문장은 제안서에서, 정답 카드는 아래 한곳의 사실을 코드로 판정한다."""
    dong, myeon = "경기도 한빛시 새솔동 12", "경기도 한빛시 솔내면 34"
    facts = {"facility": "보도도로", "address": dong, "place": "도로"}
    reply = {"reply_text": "해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다.",
             "quote": "우리 시 소관이 아니므로", "from_agency": "한빛시청", "disposition": "소관아님",
             "transferred": False, "named_agency": "경기도청", "channel": "전자", "claimed": {"road": "지방도"}}
    inputs = {
        "S1": ("route_report", {**facts, "text": "보도블록이 깨져서 휠체어가 못 지나가요"}),
        "S2-가": ("judge_reply", {"facts": {**facts, "address": myeon}, "reply": reply}),
        "S2-나": ("judge_reply", {"facts": facts, "reply": reply}),
        "S3": ("judge_reply", {
            "facts": {**facts, "facility": "신호표지"},
            "reply": {"reply_text": "신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.",
                      "quote": "경찰서 위탁 사무이므로", "from_agency": "시청", "disposition": "소관아님",
                      "transferred": False, "named_agency": "한빛경찰서", "channel": "전자"},
            "history": [{"from_agency": "한빛경찰서 교통과", "disposition": "소관아님", "transferred": True,
                         "named_agency": "시청", "channel": "전자", "quote": "신호기는 시청 소관"}],
        }),
    }
    out = []
    for case in scenarios():
        expected = service.call(*inputs[case["id"]])
        if expected.get("key") != case["key"]:
            raise EvalError("로컬 기준과 제안서의 재현키가 다릅니다")
        out.append({**case, "display_markdown": expected["display_markdown"]})
    return out


def parse_response(raw):
    try:
        outputs = json.loads(raw)["outputs"]
        if not isinstance(outputs, list) or len(outputs) != 1:
            raise EvalError("출력은 한 개여야 합니다")
        messages = outputs[0]["outputs"]
        if not isinstance(messages, list) or len(messages) != 1:
            raise EvalError("출력 메시지는 한 개여야 합니다")
        text = messages[0]["results"]["message"]["text"]
    except (ValueError, KeyError, IndexError, TypeError):
        raise EvalError("JSON 또는 공급자 응답 형식 오류") from None
    if not isinstance(text, str) or not text.strip():
        raise EvalError("빈 응답 또는 답변 형식 오류")
    return text


def grade(case, text):
    # 줄바꿈 전송 형식만 통일한다. 제목·공백·추가 문장까지 원문과 같아야 한다.
    key_ok = re.findall(r"재현키\s+([0-9a-f]{8})(?![0-9a-f])", text) == [case["key"]]
    card_ok = text.replace("\r\n", "\n") == case["display_markdown"].replace("\r\n", "\n")
    return {"ok": key_ok and card_ok, "key_ok": key_ok, "card_ok": card_ok}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None  # 다른 주소에 인증 헤더를 넘기지 않는다.


def request(endpoint, key, say, timeout):
    req = urllib.request.Request(endpoint, json.dumps({"input_value": say}, ensure_ascii=False).encode("utf-8"),
                                 {"Content-Type": "application/json", "x-api-key": key}, method="POST")
    try:
        with urllib.request.build_opener(NoRedirect()).open(req, timeout=timeout) as res:
            raw = res.read(1024 * 1024 + 1)
    except urllib.error.HTTPError as error:
        code = error.code
        error.close()
        raise EvalError(f"HTTP {code}") from None
    except (OSError, ValueError, http.client.HTTPException):
        raise EvalError("연결 실패 또는 시간 초과") from None
    if len(raw) > 1024 * 1024:
        raise EvalError("응답이 1 MiB를 넘습니다")
    return parse_response(raw)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--self-test", action="store_true", help="가짜 응답 검사만 실행 (네트워크 없음)")
    mode.add_argument("--list", action="store_true", help="시나리오와 정답 재현키 목록 (네트워크 없음)")
    mode.add_argument("--case", choices=("S1", "S2-가", "S2-나", "S3", "all"), help="실제 빌더에서 실행할 사례")
    ap.add_argument("--repeat", type=int, default=1, help="사례별 반복 횟수 (기본 1)")
    ap.add_argument("--interval", type=int, default=0, help="요청 종료 뒤 대기 초. 총 2회 이상이면 361 이상 필수")
    ap.add_argument("--timeout", type=int, default=120, help="요청 제한 초 (1~300, 기본 120)")
    opt = ap.parse_args(argv)
    if opt.self_test:
        import unittest
        result = unittest.TextTestRunner().run(unittest.defaultTestLoader.loadTestsFromName("test_builder_eval"))
        return 0 if result.wasSuccessful() else 1
    if not opt.case and not opt.list:
        ap.print_help()
        return 2
    if opt.repeat < 1 or not 1 <= opt.timeout <= 300 or opt.interval < 0:
        print("설정 오류: repeat는 1 이상, timeout은 1~300, interval은 0 이상입니다")
        return 2
    picked = [c for c in cases() if opt.list or opt.case in (c["id"], "all")]
    if opt.list:
        for case in picked:
            print(f"{case['id']} · 재현키 {case['key']}")
        return 0
    total = len(picked) * opt.repeat
    if total > 1 and opt.interval < 361:
        print("설정 오류: 새 세션을 여러 번 만들 때는 --interval 361 이상이 필요합니다")
        return 2
    endpoint, key = os.environ.get("BUILDER_ENDPOINT", "").strip(), os.environ.get("BUILDER_API_KEY", "").strip()
    try:
        url = urllib.parse.urlsplit(endpoint)
        valid = (url.scheme == "https" and url.hostname and not url.username and not url.password
                 and url.path == "/agent/v1/run" and not url.query and not url.fragment
                 and not any(c.isspace() for c in endpoint))
    except ValueError:
        valid = False
    if not valid or not key or any(c.isspace() for c in key) or not key.isascii():
        print("설정 오류: BUILDER_ENDPOINT에 HTTPS 실행 URL, BUILDER_API_KEY에 API 키가 필요합니다")
        return 2
    passed = 0
    for n, case in enumerate(picked * opt.repeat, 1):
        if n > 1:
            print(f"새 세션 전 {opt.interval}초 대기", flush=True)
            time.sleep(opt.interval)
        try:
            result = grade(case, request(endpoint, key, case["say"], opt.timeout))
            passed += result["ok"]
            state = "통과" if result["ok"] else "실패"
            print(f"[{n}/{total}] {case['id']} {state} · 재현키 {'일치' if result['key_ok'] else '불일치'}"
                  f" · 카드 원문 {'일치' if result['card_ok'] else '불일치'}", flush=True)
        except EvalError as error:
            print(f"[{n}/{total}] {case['id']} 실패 · {error}", flush=True)
    print(f"빌더 실행 검사: {passed}/{total} 통과")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
