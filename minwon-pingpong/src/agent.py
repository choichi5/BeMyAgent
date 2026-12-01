"""외부 LLM API(Anthropic): 주민의 말을 도구 호출 1번으로 바꾼다. 판정과 카드는 service가 만들고 모델은 카드를 다시 쓰지 않는다.

LLM_CHAT=1일 때만 켜진다. 키는 ANTHROPIC_API_KEY 환경변수에서 SDK가 읽는다. 요금은 키 주인이 낸다.
"""
import os
import threading
import time

import service

MODEL = os.environ.get("LLM_MODEL", "claude-haiku-5-5")
# shortcut: 하루 호출 수를 이 프로세스의 메모리에 센다. 다시 켜면 0이 되므로 진짜 상한은 Console의 지출 한도로 건다
DAILY = int(os.environ.get("LLM_DAILY", "50"))
MAX_TURNS, MAX_TRIES = 12, 3
SYSTEM = (service.HERE / "prompt.md").read_text(encoding="utf-8").split("\n---\n", 1)[1].strip()
_used, _lock = {}, threading.Lock()
_client = None


def on():
    return os.environ.get("LLM_CHAT") == "1"


def client():
    global _client
    if _client is None:
        import anthropic  # 켠 경우에만 필요하다 (requirements-llm.txt)
        _client = anthropic.Anthropic(timeout=60.0, max_retries=1)
    return _client


def _spend():
    """API를 한 번 부를 수 있으면 세고 True."""
    today = time.strftime("%Y-%m-%d")
    with _lock:
        n = _used.get(today, 0)
        if n >= DAILY:
            return False
        _used.clear()
        _used[today] = n + 1
        return True


def _messages(raw):
    """[{role, text}] → API 메시지. 개인정보 형태는 보내기 전에 가린다."""
    if not isinstance(raw, list) or not 0 < len(raw) <= MAX_TURNS:
        raise service.ToolError("BAD_INPUT", f"messages: 1~{MAX_TURNS}개의 목록이어야 합니다. 길면 새 대화로 시작해 주세요")
    out = []
    for m in raw:
        service._obj(m, "messages", ("role", "text"))
        out.append({"role": service._enum(m, "role", ("user", "assistant")),
                    "content": service.render.mask(service._str(m, "text", 2 * service.MAX_REPLY))})
    if out[0]["role"] != "user" or out[-1]["role"] != "user":
        raise service.ToolError("BAD_INPUT", "messages: 주민의 말로 시작하고 끝나야 합니다")
    return out


def _ask(messages, tools):
    # Haiku 5.5는 서버 쪽 대체 모델을 지원하지 않는다
    fallback = {} if "haiku" in MODEL else {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    return client().beta.messages.create(
        model=MODEL, max_tokens=16000, output_config={"effort": "medium"}, tools=tools, messages=messages,
        system=[{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        tool_choice={"type": "auto", "disable_parallel_tool_use": True}, **fallback)


def answer(raw, schemas):
    """대화 → {"tool", "args", 도구 결과…} 또는 {"reply"} 또는 {"error", "message"}."""
    try:
        messages = _messages(raw)
        import anthropic
    except service.ToolError as e:
        return {"error": e.code, "message": str(e)}
    except ImportError:
        return {"error": "LLM_OFF", "message": "anthropic 패키지가 없습니다"}
    tools = [{"name": t["name"], "description": t["description"], "input_schema": t["inputSchema"]} for t in schemas]
    try:
        for _ in range(MAX_TRIES):
            if not _spend():
                return {"error": "LLM_LIMIT", "message": "오늘 쓸 수 있는 횟수를 넘었습니다. 값을 직접 골라 주세요"}
            r = _ask(messages, tools)
            if r.stop_reason in ("refusal", "max_tokens"):  # 잘린 도구 입력은 쓰지 않는다
                return {"error": "LLM_STOPPED", "message": "답을 만들지 못했습니다. 짧게 다시 적어 주세요"}
            use = next((b for b in r.content if b.type == "tool_use"), None)
            if use is None:
                text = "".join(b.text for b in r.content if b.type == "text").strip()
                return {"reply": text} if text else {"error": "LLM_STOPPED", "message": "답이 비었습니다. 다시 적어 주세요"}
            args = use.input
            out = service.call(use.name, args) if use.name in service.TOOLS else {"error": "BAD_INPUT", "message": "없는 도구입니다"}
            if "error" not in out:
                return {"tool": use.name, "args": args, **out}
            messages += [{"role": "assistant", "content": r.content},
                         {"role": "user", "content": [{"type": "tool_result", "tool_use_id": use.id, "is_error": True,
                                                       "content": f"{out['error']}: {out['message']}"}]}]
        return {"error": out["error"], "message": "말에서 필요한 값을 뽑지 못했습니다. 값을 직접 골라 주세요"}
    except (anthropic.AuthenticationError, anthropic.PermissionDeniedError, anthropic.BadRequestError, anthropic.NotFoundError) as e:
        print(f"llm {type(e).__name__}", flush=True)  # 키나 입력이 담길 수 있어 내용은 남기지 않는다
        return {"error": "LLM_CONFIG", "message": "AI 설정에 문제가 있습니다. 값을 직접 골라 주세요"}
    except anthropic.RateLimitError:
        return {"error": "LLM_BUSY", "message": "AI가 바쁩니다. 잠시 뒤에 다시 시도해 주세요"}
    except (anthropic.APIStatusError, anthropic.APIConnectionError) as e:
        print(f"llm {type(e).__name__}", flush=True)
        return {"error": "LLM_DOWN", "message": "AI에 연결하지 못했습니다. 값을 직접 골라 주세요"}
    except anthropic.AnthropicError as e:  # 키가 없으면 SDK가 호출 때 알린다
        print(f"llm {type(e).__name__}", flush=True)
        return {"error": "LLM_CONFIG", "message": "AI 설정에 문제가 있습니다. 값을 직접 골라 주세요"}
