"""생활민원 접수 준비 템플릿. 접수 경로를 안내하며 법적 소관은 판정하지 않는다."""
import re

import render
from engine import key


VERSION = "0.2.0"
SAFETY = {"name": "안전신문고", "url": "https://www.safetyreport.go.kr"}
SEOUL = {"name": "서울 스마트불편신고", "url": "https://smartreport.seoul.go.kr"}
EPEOPLE = {"name": "국민신문고", "url": "https://www.epeople.go.kr"}
PRECAUTION = "현재 사람이 다칠 위험·화재·붕괴가 있으면 접근하지 말고 119(화재·구조) 또는 112(경찰)에 신고하세요."


def _safe(value):
    if isinstance(value, str):
        return render.mask(render.clean(value))
    if isinstance(value, dict):
        return {name: _safe(item) for name, item in value.items()}
    if isinstance(value, list):
        return [_safe(item) for item in value]
    return value


def _details(facts):
    location = facts["address"] or "(정확한 위치 확인 필요)"
    lines = [f"위치는 {location}입니다.", f"관찰한 내용은 다음과 같습니다: {facts['text']}"]
    if facts["occurred_at"]:
        lines.append(f"발생하거나 확인한 때는 {facts['occurred_at']}입니다.")
    if facts["requested_action"]:
        lines.append(f"요청드리는 사항은 다음과 같습니다: {facts['requested_action']}")
    return lines


def _followup(facts, reply):
    sender = reply["from_agency"]
    recipient = reply["named_agency"] if reply["transferred"] and reply["named_agency"] else sender
    if reply["transferred"]:
        action = "이송 확인"
        request = ("이송받은 민원의 접수 여부와 처리 상태를 알려 주시기 바랍니다." if reply["named_agency"]
                   else "이송한 기관 이름과 이송 일자, 접수 확인 방법을 알려 주시기 바랍니다.")
    elif reply["disposition"] == "처리":
        action = "처리 확인"
        request = "안내받은 처리 내용과 현재 진행 상태, 추가 확인 방법을 알려 주시기 바랍니다."
    elif reply["disposition"] == "보류":
        action = "보완·보류 확인"
        request = "보완이 필요한 항목과 제출 방법, 보류 사유를 구체적으로 알려 주시기 바랍니다. 확인 가능한 자료를 보완하겠습니다."
    elif reply["disposition"] == "소관아님":
        action = "소관·이송 설명 요청"
        request = "소관이 아니라고 본 이유와 확인한 관리 주체, 이송 여부를 알려 주시기 바랍니다. 이송이 필요하다면 가능한 절차도 안내해 주시기 바랍니다."
    else:
        action = "회신 설명 요청"
        request = "이번 회신이 처리·보완·이송 중 어떤 상태인지와 그 이유, 다음 확인 방법을 알려 주시기 바랍니다."
    draft = [f"{recipient}에 기존 민원의 후속 확인을 요청드립니다.", *_details(facts),
             f'{sender}의 회신에서 "{reply["quote"]}"라는 내용을 확인했습니다.', request,
             "기존 접수번호와 관련 자료를 함께 확인해 주시기 바랍니다."]
    return action, recipient, "\n".join(draft)


def prepare(facts, immediate_danger, reply, history):
    facts, reply, history = _safe(facts), _safe(reply), _safe(history)
    result = {"kind": "petition", "stage": "first", "action": "접수 준비", "recipient": None,
              "facts": facts, "ask": [], "notes": [], "history": history, "channels": [], "draft": None}
    if reply:
        # 부분 인용이 '담당자:' 같은 앞말을 빼면 원문에서 가린 이름이 다시 드러날 수 있다.
        if reply["quote"] not in reply["reply_text"]:
            reply["quote"] = reply["reply_text"]
        result["reply"] = reply
    if immediate_danger:
        result.update(stage="urgent", action="긴급 안내", notes=[PRECAUTION, "일반 민원 글보다 안전 확보가 먼저입니다."])
    else:
        result["notes"] = ["접수 경로 안내입니다. 법적 소관을 확정하지 않습니다.", PRECAUTION]
        if not facts["address"]:
            result["ask"].append("정확한 위치를 적어 주세요. 가까운 건물·도로명·사진도 도움이 됩니다.")
        elif not re.match(r"^(?:서울|부산|대구|인천|광주|대전|울산|세종|경기|강원|충북|충남|전북|전남|경북|경남|제주|[가-힣]+[시도군구])\s+\S", facts["address"]):
            result["ask"].append("시·도와 가까운 건물·도로명 등 정확한 위치를 확인해 주세요.")
        if reply:
            action, recipient, draft = _followup(facts, reply)
            result.update(stage="followup", action=action, recipient=recipient, draft=draft, channels=[dict(EPEOPLE)])
            result["notes"].append("기존 접수번호와 처리 상태부터 확인하세요. 같은 내용을 새로 반복 접수하지 마세요.")
            if action == "처리 확인":
                result["notes"].append("안내받은 조치부터 확인하세요. 추가 확인이 필요할 때 아래 글을 쓰세요.")
            if reply["channel"] == "전화":
                result["notes"].append("전화로 들은 내용입니다. 기존 접수 경로에서 서면 확인을 요청하세요.")
        else:
            channels = [dict(SAFETY), dict(EPEOPLE)]
            if re.match(r"^서울(?:특별시|시)?(?:\s|$)", facts["address"]):
                channels.insert(0, dict(SEOUL))
            result["channels"] = channels
            result["draft"] = "\n".join(["생활 불편 사항의 확인과 조치를 요청드립니다.", *_details(facts),
                "현장 상황과 관리 주체를 확인하고 가능한 조치와 처리 절차를 안내해 주시기 바랍니다.",
                "다른 기관의 확인이 필요하다면 이송 가능 여부와 다음 절차를 알려 주시기 바랍니다."])
            result["notes"].append("분야별 접수 가능 여부는 각 서비스에서 확인하세요. 내용을 확인·수정한 뒤 한 경로로 직접 제출하세요.")
    token = key(result)
    return {"result": result, "key": token, "display_markdown": _card(result, token)}


def _card(result, token):
    title = "긴급 안내" if result["stage"] == "urgent" else "접수 준비" if result["stage"] == "first" else "회신 후속 준비"
    lines = [f"## {title}", f"**다음 행동:** {result['action']}"]
    if result["recipient"]:
        lines.append(f"**보낼 곳:** {result['recipient']} (회신에 적힌 기관)")
    if result["channels"]:
        lines += ["", "**공식 접수 경로**", *(f"- [{item['name']}]({item['url']})" for item in result["channels"])]
    if result["ask"]:
        lines += ["", "**추가 정보**", *(f"- {item}" for item in result["ask"])]
    if result["stage"] == "followup":
        lines += ["", "**회신 기록**"]
        for index, step in enumerate([*result["history"], result["reply"]], 1):
            transfer = f" · 이송: {step['named_agency'] or '기관 확인 필요'}" if step["transferred"] else ""
            lines.append(f"- {index}. {step['from_agency']} · {step['disposition']}{transfer}")
            if step["quote"]:
                lines.append(f"> {step['quote']}")
    if result["draft"]:
        lines += ["", "**복사할 글** (확인 후 직접 제출)", *(f"> {line}" for line in result["draft"].split("\n"))]
    lines += ["", *(f"⚠️ {note}" for note in result["notes"]), "", f"`접수 준비 {VERSION} · 재현키 {token}`"]
    return "\n".join(lines)
