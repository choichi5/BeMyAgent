"""말로 입력(agent.py) 점검: 가짜 API 서버를 띄워 실제 SDK로 부른다. 요금과 키가 들지 않는다.

준비: pip install -r requirements-llm.txt   실행: python test_agent.py
"""
import json
import os
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer

seen, queue = [], []


class Fake(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
        status, body = queue.pop(0)
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


fake = HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=fake.serve_forever, daemon=True).start()
for name in [k for k in os.environ if k.startswith("ANTHROPIC_")]:  # 이 PC의 로그인 정보를 쓰지 않는다
    del os.environ[name]
os.environ.update(ANTHROPIC_BASE_URL=f"http://127.0.0.1:{fake.server_address[1]}", ANTHROPIC_API_KEY="test-only", LLM_CHAT="1")
os.environ.pop("LLM_MODEL", None)

import agent  # noqa: E402
import server  # noqa: E402


def message(*content, stop="tool_use"):
    return 200, {"id": "msg_1", "type": "message", "role": "assistant", "model": agent.MODEL, "content": list(content),
                 "stop_reason": stop, "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}


def tool(name, args):
    return {"type": "tool_use", "id": "toolu_1", "name": name, "input": args}


def say(*replies, text="보도블록이 깨졌어요"):
    queue[:] = replies
    seen.clear()
    return agent.answer([{"role": "user", "text": text}], server.TOOLS)


S1 = dict(facility="보도도로", address="경기도 한빛시 새솔동 12", place="도로", road="모름", text="보도블록이 깨졌어요")
THINK = {"type": "thinking", "thinking": "", "signature": "sig"}

# 값만 뽑으면 카드는 서버가 만든다. 카드를 만든 뒤 모델을 다시 부르지 않는다
out = say(message(THINK, tool("route_report", S1)), text="제 번호는 010-1234-5678이에요")
assert out["key"] == "a9a0e55a" and out["tool"] == "route_report" and len(seen) == 1, out
sent = seen[0]
assert "1234-5678" not in json.dumps(sent, ensure_ascii=False)  # 보내기 전에 가린다
assert sent["model"] == "claude-haiku-5-5" and "fallbacks" not in sent  # Haiku에는 서버 쪽 대체 모델이 없다
assert [t["name"] for t in sent["tools"]] == list(agent.service.TOOLS)
assert "temperature" not in sent and sent["tool_choice"]["type"] == "auto"

# 시설 5종 밖의 생활민원도 서버 카드 한 장으로 끝내며 모델이 다시 쓰지 않는다.
petition = {"text": "서울용두동에 가로수가 쓰러져있어", "address": "서울 용두동"}
out = say(message(tool("prepare_petition", petition)), text=petition["text"])
assert out["tool"] == "prepare_petition" and out["result"]["kind"] == "petition" and len(seen) == 1, out
assert out["display_markdown"] == agent.service.prepare_petition(petition)["display_markdown"]
assert petition["text"] in out["result"]["draft"] and "도로 종류" not in out["display_markdown"]

# 회신을 받은 뒤에도 원래 민원과 실제 회신을 같은 도구로 전달한다.
followup = {**petition, "reply": {"from_agency": "구청", "reply_text": "사진과 정확한 위치를 알려 주세요.",
            "disposition": "보류", "transferred": False}}
out = say(message(tool("prepare_petition", followup)), text="구청이 사진과 정확한 위치를 알려 달래요")
assert out["result"]["stage"] == "followup" and out["result"]["recipient"] == "구청" and len(seen) == 1, out

agent.MODEL = "claude-opus-5-5"
assert "key" in say(message(tool("route_report", S1))) and seen[0]["fallbacks"] == "default"
agent.MODEL = "claude-haiku-5-5"

# 도구가 거절하면 이유를 돌려주고 다시 시킨다. 생각 블록은 바꾸지 않고 돌려보낸다
out = say(message(THINK, tool("route_report", {**S1, "road": "큰길"})), message(tool("route_report", S1)))
assert out["key"] == "a9a0e55a" and len(seen) == 2, out
turn = seen[1]["messages"]
assert turn[1]["content"][0] == THINK and turn[2]["content"][0]["is_error"] is True, turn
assert say(*[message(tool("delete_all", {}))] * 3)["error"] == "BAD_INPUT" and len(seen) == 3

# 도구 없이 묻기만 한 답, 거절, 잘린 답
assert say(message({"type": "text", "text": "어떤 시설인가요?"}, stop="end_turn")) == {"reply": "어떤 시설인가요?"}
assert say(message(stop="refusal"))["error"] == "LLM_STOPPED"
assert say(message(tool("route_report", S1), stop="max_tokens"))["error"] == "LLM_STOPPED"

# API 오류는 안쪽 내용을 보여 주지 않는다
for status, want in ((401, "LLM_CONFIG"), (404, "LLM_CONFIG"), (429, "LLM_BUSY"), (529, "LLM_DOWN")):
    out = say(*[(status, {"type": "error", "error": {"type": "x", "message": "secret-detail"}})] * 4)
    assert out["error"] == want and "secret" not in json.dumps(out), (status, out)

# 하루 상한을 넘으면 API를 부르지 않는다
agent._used.clear()
agent.DAILY = 1
assert "key" in say(message(tool("route_report", S1)))
assert say()["error"] == "LLM_LIMIT" and not seen
agent.DAILY = 10 ** 6

# 서버 주소로도 같은 결과가 나온다
httpd = server.make(port=0)
threading.Thread(target=httpd.serve_forever, daemon=True).start()
BASE = f"http://127.0.0.1:{httpd.server_address[1]}"


def chat(body):
    req = urllib.request.Request(BASE + "/api/chat", json.dumps(body).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, json.load(e)


queue[:] = [message(tool("route_report", S1))]
assert chat({"messages": [{"role": "user", "text": "보도블록"}]})[1]["key"] == "a9a0e55a"
assert chat([1])[0] == 400
assert json.load(urllib.request.urlopen(BASE + "/healthz"))["chat"] is True

# 키가 없으면 서버가 죽지 않고 설정 문제라고 알린다
del os.environ["ANTHROPIC_API_KEY"]
os.environ["ANTHROPIC_CONFIG_DIR"] = os.path.join(os.path.dirname(os.path.abspath(__file__)), "no-such-dir")
agent._client = None
assert say()["error"] == "LLM_CONFIG" and not seen
httpd.shutdown()
fake.shutdown()
print("AGENT OK")
