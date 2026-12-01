"""화면 + 서버 스모크: 진짜 브라우저로 웹 화면을 눌러 시나리오를 확인하고 시연 GIF를 만든다. 빌더 없이 돈다.

준비: pip install playwright pillow   (브라우저는 PC의 Edge, 자막 글꼴은 Windows의 맑은 고딕)
실행: python ui_smoke.py            화면 점검 + 말로 쓰기(실제 Haiku, Claude Code CLI, 계정 사용량) + GIF
      python ui_smoke.py --no-llm   AI 없이 화면만 점검 (GIF는 만들지 않는다)
      python ui_smoke.py --api      말로 쓰기를 외부 LLM API로 (ANTHROPIC_API_KEY, 요금)
      python ui_smoke.py --serve    점검 없이 서버만 켠다. API 키 없이 말로 쓰기를 직접 써 본다
"""
import argparse
import io
import tempfile
import threading

import agent
import llm_eval
import server
import service

GIF = service.HERE.parent / "gif" / "8_실제화면_시연.gif"
W, H, BAR = 1000, 700, 60
# 시나리오 번호 → (입력할 때 자막, 결과 자막)
CAPTIONS = {
    "S1": ("① 처음 신고: 평소 말로 적습니다", "보낼 곳, 근거 조문, 복사할 글"),
    "S2-가": ("② 시청의 답을 그대로 붙여 넣습니다 (주소: 솔내면)", "면 지역: 시청 설명이 맞음 → 이송 요청"),
    "S2-나": ("③ 답은 글자까지 같고, 주소만 새솔동", "동 지역: 기준과 어긋남 → 재검토 요청"),
    "S3": ("④ 경찰서와 시청이 서로 미룰 때", "왕복 기록과 국민권익위원회 조정 요청 초안"),
}


def cli_answer(base):
    """agent.answer 자리에 끼우는 Claude Code CLI. 카드는 API 경로처럼 서버가 만든 것을 돌려준다."""
    cli, cwd = llm_eval.find_cli(), tempfile.mkdtemp(prefix="minwon-ui-")

    def answer(raw, schemas):
        try:
            messages = agent._messages(raw)  # 검증과 개인정보 가림은 API 경로와 같다
        except service.ToolError as e:
            return {"error": e.code, "message": str(e)}
        say = messages[0]["content"] if len(messages) == 1 else "\n\n".join(
            ("주민: " if m["role"] == "user" else "너: ") + m["content"] for m in messages)
        calls, final, error = llm_eval.ask(cli, say, agent.MODEL, base + "/mcp", agent.SYSTEM, cwd)
        for name, args in reversed(calls):
            out = service.call(name, args) if name in service.TOOLS else {"error": "BAD_INPUT"}
            if "error" not in out:
                return {"tool": name, "args": args, **out}
        if final and not calls and not error:
            return {"reply": final}
        return {"error": "LLM_DOWN", "message": "AI가 답을 만들지 못했습니다. 값을 직접 골라 주세요"}

    return answer


def wait_key(pg, key):
    pg.wait_for_selector(f"#out .key:has-text('{key}')", timeout=15000)


def check_ui(pg, cases):
    """AI 없이 누를 수 있는 것: 시연 버튼, 비교, 근거, 직접 입력과 왕복 기록, 태그, 오류, 좁은 화면."""
    for case in cases:
        pg.click(f"[data-demo='{case['id'][1:]}']")
        wait_key(pg, case["key"])
    print("통과  시연 버튼 4개의 재현키")

    pg.click("#compare")
    pg.wait_for_selector("#out.pair article:nth-child(2)")
    for case in cases[1:3]:
        wait_key(pg, case["key"])
    pg.set_viewport_size({"width": 375, "height": 800})
    assert pg.evaluate("document.documentElement.scrollWidth") <= 375, "좁은 화면에서 가로로 넘침"
    pg.set_viewport_size({"width": W, "height": H})
    pg.locator("#out button:has-text('근거 조문 보기')").first.click()
    pg.wait_for_selector("#out a:has-text('국가법령정보센터 원문')")
    print("통과  나란히 비교, 375px, 근거 조문 보기")

    # 시나리오 3을 손으로 입력한다. 첫 답은 기록에 담고 둘째 답으로 확인한다
    pg.click("button[type=reset]")
    pg.select_option("#facility", "신호표지")
    pg.fill("#address", "경기도 한빛시 새솔동 12")
    pg.fill("#text", "신호등이 꺼져 있어요")
    pg.click("#mode-reply")
    pg.fill("#reply_text", "신호기는 시청 소관")
    pg.fill("#from_agency", "경찰서")
    pg.check("#transferred")
    pg.fill("#named_agency", "시청")
    pg.click("#add-history")
    assert pg.locator("#history li").count() == 1
    pg.fill("#reply_text", "신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.")
    pg.fill("#from_agency", "시청")
    pg.fill("#named_agency", "경찰서")
    pg.click("#form button[type=submit]")
    wait_key(pg, cases[3]["key"])
    print("통과  직접 입력과 왕복 기록 (시나리오 3과 같은 재현키)")

    pg.fill("#reply_text", "우리 소관이 아닙니다 <img src=x onerror=alert(1)>")
    pg.click("#form button[type=submit]")
    pg.wait_for_selector("#out article:has-text('img src')")
    assert pg.locator("#out img").count() == 0, "회신의 태그가 화면에 요소로 들어감"
    pg.fill("#from_agency", "")
    pg.click("#form button[type=submit]")
    pg.wait_for_selector("#out .error")
    print("통과  태그는 글자로만, 빠진 값은 오류 안내")


class Film:
    """화면을 찍어 자막을 붙이고 GIF로 묶는다."""

    def __init__(self, pg):
        from PIL import ImageFont
        # shortcut: Windows 글꼴 경로를 그대로 쓴다. 다른 OS에서 녹화하게 되면 글꼴 경로를 옵션으로 받는다
        face = lambda name, size: ImageFont.truetype("C:/Windows/Fonts/" + name, size)
        self.pg, self.frames, self.times = pg, [], []
        self.caption, self.big, self.small = face("malgunbd.ttf", 21), face("malgunbd.ttf", 40), face("malgun.ttf", 23)

    def shot(self, text, ms):
        from PIL import Image, ImageDraw
        frame = Image.new("RGB", (W, H + BAR), "#17202b")
        frame.paste(Image.open(io.BytesIO(self.pg.screenshot())).convert("RGB"), (0, 0))
        ImageDraw.Draw(frame).text((W / 2, H + BAR / 2), text, font=self.caption, fill="white", anchor="mm")
        self.frames.append(frame)
        self.times.append(ms)

    def title(self, head, lines, ms):
        from PIL import Image, ImageDraw
        frame = Image.new("RGB", (W, H + BAR), "#1559c7")
        draw = ImageDraw.Draw(frame)
        draw.text((W / 2, 260), head, font=self.big, fill="white", anchor="mm")
        for i, line in enumerate(lines):
            draw.text((W / 2, 340 + 46 * i), line, font=self.small, fill="white", anchor="mm")
        self.frames.append(frame)
        self.times.append(ms)

    def walk(self, text, ms=2600):
        """결과 영역의 위에서 아래까지 천천히 내려간다. 화면이 바뀔 때마다 ms만큼 멈춘다."""
        top, end = self.pg.evaluate("""() => { const r = document.querySelector('#out').getBoundingClientRect();
            return [r.top + scrollY - 12, r.bottom + scrollY - innerHeight + 12]; }""")
        self.pg.evaluate("y => scrollTo(0, y)", top)
        self.shot(text, ms)
        y = self.pg.evaluate("scrollY")
        while y < end - 5:
            for _ in range(4):
                y = min(end, y + 95)
                self.pg.evaluate("y => scrollTo(0, y)", y)
                self.shot(text, 90)
                if y >= end:
                    break
            self.times[-1] = ms

    def save(self, path):
        from PIL import Image
        # 모든 장면에 같은 색표를 써서 깜빡임을 막는다
        strip = Image.new("RGB", (W, (H + BAR) * 4))
        for i, k in enumerate((0, len(self.frames) // 4, len(self.frames) // 2, len(self.frames) - 3)):
            strip.paste(self.frames[k], (0, i * (H + BAR)))
        palette = strip.quantize(128)
        frames = [f.quantize(palette=palette, dither=0) for f in self.frames]
        frames[0].save(path, save_all=True, append_images=frames[1:], duration=self.times, loop=0, optimize=True, disposal=1)
        print(f"GIF {path.name}: {len(frames)}장, {sum(self.times) / 1000:.0f}초, {path.stat().st_size / 1e6:.1f}MB")


def record(pg, cases, how):
    """말로 쓰기로 시나리오를 실행해 재현키를 확인하면서 녹화한다. 하나라도 어긋나면 GIF를 만들지 않는다."""
    film = Film(pg)
    film.title("민원 핑퐁 종결자", ["“저희 소관이 아닙니다”를 받은 다음을 돕는 AI 에이전트",
                             f"실제 서버 화면 · ①~④ 모델 Claude Haiku 5.5 ({how})"], 2800)
    pg.reload()
    pg.wait_for_selector("#chat:not([hidden])")
    for case in cases:
        typing, result = CAPTIONS[case["id"]]
        pg.click("#chat-new")
        assert pg.locator("#out .key").count() == 0, "새 대화에 지난 카드가 남음"
        pg.evaluate("scrollTo(0, 0)")
        text = case["say"]
        for n in [*range(16, len(text), 18), len(text)]:
            pg.fill("#say", text[:n])
            film.shot(typing, 110)
        film.times[-1] = 1600
        pg.click("#chat-send")
        film.shot("AI가 사실을 뽑는 중 (기다린 시간은 줄였습니다)", 1100)
        pg.wait_for_selector("#chat-send:not([disabled])", timeout=240000)
        shown, state = pg.inner_text("#out"), pg.inner_text("#chat-state")
        assert case["key"] in shown, f"{case['id']}: 재현키 {case['key']}가 없음. {state}\n{shown[-600:]}"
        print(f"통과  말로 쓰기 {case['id']} → {case['key']}")
        film.walk(result)
    pg.evaluate("scrollTo(0, 0)")
    pg.click("#compare")
    pg.wait_for_selector("#out.pair article:nth-child(2)")
    film.shot("⑤ 시연 버튼(AI 없이): 2-가·2-나 나란히 비교", 1200)
    film.walk("같은 답, 다른 주소 → 다른 결론 (코드 규칙이 판정)", 2200)
    film.title("뽑은 사실이 같으면 같은 재현키", [" · ".join(c["key"] for c in cases),
                                       "판정은 코드 규칙, AI는 사실만 뽑습니다 · 한빛시는 가상의 도시"], 3200)
    return film


def main():
    ap = argparse.ArgumentParser()
    mode = ap.add_mutually_exclusive_group()
    for flag in ("--no-llm", "--api", "--serve"):
        mode.add_argument(flag, action="store_true")
    opt = ap.parse_args()

    if not opt.serve:
        server.RATE = 10 ** 6  # 점검은 한 주소에서 몰아 부른다
        server.log = lambda *a: None
    httpd = server.make(port=8000 if opt.serve else 0)
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    agent.on = lambda: not opt.no_llm
    if not (opt.api or opt.no_llm):
        agent.answer = cli_answer(base)
    if opt.serve:
        print(f"{base}  말로 쓰기: Claude Code ({agent.MODEL}), 계정 사용량이 듭니다. 끄기: Ctrl+C", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            return
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    from playwright.sync_api import sync_playwright
    cases = llm_eval.scenarios()  # 제안서 5절의 입력과 재현키
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="msedge")
        pg = browser.new_page(viewport={"width": W, "height": H}, color_scheme="light")
        broken = []
        pg.on("pageerror", lambda e: broken.append(str(e)))
        pg.goto(base + "/")
        if opt.no_llm:
            pg.wait_for_load_state("networkidle")
            assert pg.locator("#chat").is_hidden(), "AI를 끄면 말로 쓰기 칸이 없어야 한다"
        check_ui(pg, cases)
        film = None if opt.no_llm else record(pg, cases, "외부 LLM API" if opt.api else "Claude Code로 연결")
        assert not broken, broken
        browser.close()
    httpd.shutdown()
    if film:
        film.save(GIF)
    print("UI SMOKE OK")


if __name__ == "__main__":
    main()
