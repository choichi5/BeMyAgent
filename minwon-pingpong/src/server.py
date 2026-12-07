"""로컬 서버: 웹 화면(GET /), REST(POST /api/<tool>), MCP(POST /mcp), GET /healthz. 표준 라이브러리만 쓴다.
말로 입력(POST /api/chat)만 외부 LLM API를 부르며 LLM_CHAT=1일 때 열린다(agent.py).

실행: python server.py   (HOST, PORT 환경변수. 기본 127.0.0.1:8000)
"""
import gzip
import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

import agent
import service

# MCP는 세션 없이 HTTP POST마다 JSON 응답 하나를 보낸다.
PROTOCOL = "2025-06-18"
MAX_BODY = 256 * 1024
# shortcut: 메모리에 접속 주소별로 센다. 프록시 뒤에 배포하면 모두 한 주소가 되므로 그때 한도나 기준을 바꾼다
RATE, WINDOW = 120, 60.0
_hits, _lock = {}, threading.Lock()
LOOPBACK = ("localhost", "127.0.0.1", "::1")
# 화면은 자기 서버만 부르고, 바깥 자원을 싣지 않으며, 다른 사이트에 끼워 넣을 수 없다
PAGE_HEADERS = {"X-Content-Type-Options": "nosniff",
                "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; "
                                           "font-src 'self'; img-src 'self' data:; connect-src 'self'; "
                                           "base-uri 'none'; form-action 'none'; frame-ancestors 'none'"}
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".woff2": "font/woff2", ".txt": "text/plain; charset=utf-8"}


def _files(folder):
    """빌드된 화면(ui/ → src/web)을 켤 때 읽어 둔다. 여기 있는 이름만 보여 주므로 다른 파일에는 닿지 않는다."""
    out = {}
    for p in folder.iterdir():
        data = p.read_bytes()
        out["/" + p.name] = (TYPES[p.suffix], data, None if p.suffix == ".woff2" else gzip.compress(data, mtime=0))
    return {**out, "/": out["/index.html"]}


FILES = _files(service.HERE / "web")


def allowed(ip, now):
    with _lock:
        for k in [k for k, v in _hits.items() if now - v[-1] >= WINDOW]:
            del _hits[k]
        recent = [t for t in _hits.get(ip, []) if now - t < WINDOW]
        ok = len(recent) < RATE
        _hits[ip] = recent + [now] if ok else recent
        return ok


def _schema(props, required):
    return {"type": "object", "properties": props, "required": required, "additionalProperties": False}


def _s(desc, enum=None):
    return {"type": "string", "description": desc, **({"enum": list(enum)} if enum else {})}


FACTS = {"facility": _s("고장 난 시설", service.FACILITY),
         "address": _s("주민이 말한 주소. 번지까지만 넣고 '앞', '길가' 같은 말은 뺀다"),
         "place": _s("자리. 말하지 않았으면 모름", service.PLACE),
         "road": _s("주민이나 회신이 직접 말한 도로 종류. facts에는 주민이 말한 것만, claimed에는 회신이 말한 것만. 없으면 모름. 시도·군도·구도는 시군구도, 특별·광역시의 시도는 특광역시도", service.ROAD),
         "owner_tag": _s("전주·통신주 표찰의 회사 이름. 모르면 모름"), "text": _s("주민이 말한 상황 그대로")}
STEP = {"from_agency": _s("답한 기관 이름. 적힌 그대로"), "disposition": _s("처리 구분", service.DISPOSITION),
        "transferred": {"type": "boolean", "description": "이송했다고 했는가"},
        "named_agency": _s("회신이 지목한 기관. 없으면 생략"),
        "channel": _s("받은 방법. 전화로 들었으면 전화, 우편·공문이면 서면, 그 밖이거나 말하지 않았으면 전자", service.CHANNEL)}
REPLY = {**STEP, "reply_text": _s("회신 원문 그대로"), "quote": _s("판단 근거 문장. 원문에서 글자 그대로 복사"),
         "claimed": _schema({"road": FACTS["road"], "place": FACTS["place"], "owner_tag": FACTS["owner_tag"]}, [])}
SHOW = " Return display_markdown exactly as provided, with no added text."
TOOLS = [
    {"name": "route_report", "description": "Find candidate agencies for a damaged facility and draft a complaint with the supporting legal provisions." + SHOW,
     "inputSchema": _schema(FACTS, ["facility"])},
    {"name": "judge_reply", "description": "Check an agency's reply against facility management rules and draft the next request." + SHOW,
     "inputSchema": _schema({"facts": _schema(FACTS, ["facility"]),
                             "reply": _schema(REPLY, ["reply_text", "quote", "from_agency", "disposition", "transferred", "channel"]),
                             "history": {"type": "array", "description": "이번 회신보다 앞선 왕복 기록",
                                         "items": _schema({**STEP, "quote": REPLY["quote"]}, ["from_agency", "disposition", "transferred"])}},
                            ["facts", "reply"])},
    {"name": "get_basis", "description": "Return the title, effective date, text, and official source URL for the cited legal provisions." + SHOW,
     "inputSchema": _schema({"basis_ids": {"type": "array", "items": {"type": "string"},
                                           "description": "카드에 적힌 조문 이름(예: 도로법 제23조제2항제3호) 또는 근거 ID"}},
                            ["basis_ids"])},
    {"name": "prepare_petition", "description": "Draft everyday civil complaints and follow-up requests with official submission links. Does not determine legal jurisdiction or violations. Use route_report or judge_reply for the five supported facility types." + SHOW,
     "inputSchema": _schema({"text": _s("관찰한 상황 그대로. 여러 문제가 있으면 모두 보존"),
                             "address": _s("주민이 말한 위치 그대로. 모르면 생략. 서울 여부도 추측하지 않음"),
                             "occurred_at": _s("발생하거나 확인한 때. 말한 경우에만 입력"),
                             "requested_action": _s("주민이 원하는 조치. 말한 경우에만 입력"),
                             "immediate_danger": {"type": "boolean", "default": False,
                                                  "description": "주민이 현재 인명 위험·화재·붕괴 등을 명시한 경우만 true. 쓰러진 나무 등 대상만으로 추측하지 않음"},
                             "reply": _schema({**STEP, "reply_text": REPLY["reply_text"],
                                               "quote": _s("원문 인용 권장. 넣을 때는 원문에서 글자 그대로 복사. 생략하면 회신 전체를 인용하며 빈 문자열은 거절")},
                                              ["reply_text", "from_agency", "disposition", "transferred"]),
                             "history": {"type": "array", "maxItems": 20, "description": "이번 회신보다 앞선 기록. 최신 회신은 reply에 입력",
                                         "items": _schema({**STEP, "quote": REPLY["quote"]}, ["from_agency", "disposition", "transferred"])}},
                            ["text"])},
]


def log(tool, out, start):
    # 회신 원문·주소는 남기지 않는다 (TA-10)
    print(f"{tool} {out.get('key') or out.get('error')} {(time.perf_counter() - start) * 1000:.0f}ms", flush=True)


def run(name, args):
    start = time.perf_counter()
    out = service.call(name, args)
    log(name, out, start)
    return out


def rpc(msg):
    """JSON-RPC 요청 하나 → 응답. 알림이면 None."""
    if not isinstance(msg, dict) or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}
    if "id" not in msg:
        return None
    method, params = msg["method"], msg.get("params") if isinstance(msg.get("params"), dict) else {}
    reply = {"jsonrpc": "2.0", "id": msg["id"]}
    if method == "initialize":
        version = params.get("protocolVersion")
        if not isinstance(version, str) or not version.strip():
            reply["error"] = {"code": -32602, "message": "protocolVersion must be a non-empty string"}
        else:
            reply["result"] = {"protocolVersion": PROTOCOL, "capabilities": {"tools": {}},
                               "serverInfo": {"name": "minwon-pingpong", "version": "0.2.0"}}
    elif method == "ping":
        reply["result"] = {}
    elif method == "tools/list":
        reply["result"] = {"tools": TOOLS}
    elif method == "tools/call" and isinstance(params.get("name"), str) and params["name"] in service.TOOLS:
        out = run(params["name"], params.get("arguments") or {})
        bad = "error" in out
        text = f"{out['error']}: {out['message']}" if bad else out["display_markdown"]
        reply["result"] = {"content": [{"type": "text", "text": text}], "structuredContent": out, "isError": bad}
    elif method == "tools/call":
        reply["error"] = {"code": -32602, "message": "Unknown tool"}
    else:
        reply["error"] = {"code": -32601, "message": "Method not found"}
    return reply


class Handler(BaseHTTPRequestHandler):
    timeout = 10

    def log_message(self, *args):
        pass

    def send(self, status, body=None):
        data = b"" if body is None else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        if data:
            self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        found = FILES.get(urlsplit(self.path).path)
        if found:
            kind, data, small = found
            headers = {**PAGE_HEADERS, "Content-Type": kind, "Vary": "Accept-Encoding",
                       "Cache-Control": "public, max-age=86400" if kind == "font/woff2" else "no-cache"}
            if small and "gzip" in self.headers.get("Accept-Encoding", ""):
                data, headers["Content-Encoding"] = small, "gzip"
            self.send_response(200)
            for name, value in {**headers, "Content-Length": str(len(data))}.items():
                self.send_header(name, value)
            self.end_headers()
            return self.wfile.write(data)
        if self.path == "/healthz":
            return self.send(200, {"ok": True, "rules": service.engine.RULES, "chat": agent.on()})
        self.send(405 if self.path == "/mcp" else 404, {"error": "NOT_FOUND"})

    def do_POST(self):
        try:
            size = int(self.headers.get("Content-Length", ""))
        except ValueError:
            return self.send(411, {"error": "BAD_INPUT"})
        # 본문을 읽지 않고 거절하면 클라이언트가 오류 대신 연결 끊김을 받는다
        if not 0 <= size <= MAX_BODY:
            self.rfile.read(min(max(size, 0), 4 * MAX_BODY))
            return self.send(413, {"error": "TOO_LONG"})
        raw = self.rfile.read(size)
        # 브라우저의 다른 사이트가 로컬 서버를 부르지 못하게 한다 (DNS rebinding)
        origin = self.headers.get("Origin")
        # 외부에 연 서버(HOST=0.0.0.0)는 자기 화면에서 온 요청(Origin과 Host가 같음)도 받는다
        public = self.server.server_address[0] not in LOOPBACK
        own = public and origin and urlsplit(origin).netloc == self.headers.get("Host")
        if origin and not own and urlsplit(origin).hostname not in LOOPBACK:
            return self.send(403, {"error": "FORBIDDEN_ORIGIN"})
        if not allowed(self.client_address[0], time.monotonic()):
            return self.send(429, {"error": "TOO_MANY_REQUESTS", "message": "요청 과다 · 잠시 후 재시도"})
        try:
            body = json.loads(raw)
        except (ValueError, RecursionError):
            return self.send(400, {"error": "BAD_INPUT", "message": "JSON이 아닙니다"})
        try:
            if self.path == "/mcp":
                version = self.headers.get("MCP-Protocol-Version")
                if version is not None and version != PROTOCOL:
                    return self.send(400, {"error": "UNSUPPORTED_PROTOCOL_VERSION", "supported": PROTOCOL})
                out = rpc(body)
                return self.send(202) if out is None else self.send(200, out)
            if self.path == "/api/chat":
                if not agent.on():
                    return self.send(404, {"error": "LLM_OFF", "message": "말로 입력 꺼짐"})
                start = time.perf_counter()
                out = agent.answer(body.get("messages") if isinstance(body, dict) else None, TOOLS)
                log("chat", out, start)
                return self.send(400 if "error" in out else 200, out)
            name = self.path.removeprefix("/api/")
            if self.path.startswith("/api/") and name in service.TOOLS:
                out = run(name, body)
                return self.send(400 if "error" in out else 200, out)
            self.send(404, {"error": "NOT_FOUND"})
        except Exception as e:  # 내부 오류 내용은 밖으로 보내지 않는다
            print(f"error {type(e).__name__}", flush=True)
            self.send(500, {"error": "INTERNAL"})


def make(host="127.0.0.1", port=8000):
    return ThreadingHTTPServer((host, port), Handler)


if __name__ == "__main__":
    host, port = os.environ.get("HOST", "127.0.0.1"), int(os.environ.get("PORT", "8000"))
    print(f"http://{host}:{port}  (화면: /, MCP: /mcp, 상태: /healthz)", flush=True)
    try:
        make(host, port).serve_forever()
    except KeyboardInterrupt:
        pass
