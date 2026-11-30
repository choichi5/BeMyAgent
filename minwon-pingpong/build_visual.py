"""시나리오·스토리보드 그림 문서 생성. 사용: python build_visual.py → 시각문서.html, pdf/시나리오_스토리보드.pdf, gif/*.gif"""
import pathlib
import subprocess
import tempfile
from html import escape

from PIL import Image

HERE = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

INK, SUB, LINE, PAPER, SOFT = "var(--ink)", "var(--sub)", "var(--line)", "var(--paper)", "var(--soft)"
TABLE, BALL, BLUE, RED = "var(--table)", "var(--ball)", "var(--blue)", "var(--red)"
TABLE_S, BALL_S, BLUE_S, RED_S = "var(--table-s)", "var(--ball-s)", "var(--blue-s)", "var(--red-s)"


def T(x, y, s, size=14, a="start", w=500, f=INK):
    out = ""
    for i, ln in enumerate(s.split("\n")):
        out += f'<text x="{x}" y="{y + i * size * 1.42:.1f}" font-size="{size}" text-anchor="{a}" font-weight="{w}" fill="{f}">{escape(ln)}</text>'
    return out


def R(x, y, w, h, f=PAPER, s=LINE, r=6, sw=1.5, dash=""):
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{f}" stroke="{s}" stroke-width="{sw}"{d}/>'


def BOX(x, y, w, h, s, size=14, f=PAPER, st=LINE, tf=INK, wt=600):
    n = s.count("\n")
    return R(x, y, w, h, f, st) + T(x + w / 2, y + h / 2 + size * 0.36 - n * size * 0.71, s, size, "middle", wt, tf)


def A(x1, y1, x2, y2, c=INK, sw=2, dash=""):
    """끝이 화살촉인 직선"""
    import math
    t = math.atan2(y2 - y1, x2 - x1)
    k = 4 + sw * 2.6
    bx, by = x2 - k * math.cos(t), y2 - k * math.sin(t)
    px, py = k * 0.5 * math.sin(t), -k * 0.5 * math.cos(t)
    d = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<line x1="{x1}" y1="{y1}" x2="{bx:.1f}" y2="{by:.1f}" stroke="{c}" stroke-width="{sw}"{d}/>'
            f'<polygon points="{x2},{y2} {bx + px:.1f},{by + py:.1f} {bx - px:.1f},{by - py:.1f}" fill="{c}"/>')


def PERSON(x, y, k=1.0, c=BALL):
    """(x,y)=발밑 가운데"""
    return (f'<g transform="translate({x} {y}) scale({k})"><circle cx="0" cy="-62" r="15" fill="{c}"/>'
            f'<path d="M-24 0 V-18 Q-24 -42 0 -42 Q24 -42 24 -18 V0 Z" fill="{c}"/></g>')


def BLDG(x, y, label, c=TABLE, k=1.0, size=18):
    """관공서: (x,y)=바닥 가운데"""
    g = f'<g transform="translate({x} {y}) scale({k})"><polygon points="-62,-74 0,-108 62,-74" fill="{c}"/>'
    g += f'<rect x="-56" y="-74" width="112" height="74" fill="{c}"/>'
    for i in (-38, -12, 14):
        g += f'<rect x="{i}" y="-34" width="24" height="34" fill="{PAPER}" opacity=".35"/>'
    g += f'<text x="0" y="-48" font-size="{size}" text-anchor="middle" font-weight="700" fill="var(--on)">{label}</text></g>'
    return g


def BUB(x, y, w, h, s, f, size=16, tf=INK, tail="l"):
    tx = x + 22 if tail == "l" else x + w - 22
    dx = -10 if tail == "l" else 10
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="{f}"/>'
            f'<polygon points="{tx - 9},{y + h - 1} {tx + 9},{y + h - 1} {tx + dx},{y + h + 13}" fill="{f}"/>'
            + T(x + 16, y + 10 + size, s, size, f=tf))


def BALLDOT(x, y, r=10):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{BALL}"/>'


def CARD(x, y, w, h, title, body, c, size=16, key=""):
    g = R(x, y, w, h, PAPER, c, 8, 2.5) + f'<path d="M{x} {y + 40} V{y + 8} q0 -8 8 -8 H{x + w - 8} q8 0 8 8 V{y + 40} Z" fill="{c}"/>'
    g += T(x + 14, y + 27, title, 18, w=700, f="var(--on)") + T(x + 14, y + 66, body, size)
    if key:
        g += T(x + w - 12, y + h - 12, "재현키 " + key, 13, "end", 600, SUB)
    return g


def SVG(w, h, body, label, cls=""):
    return f'<svg class="{cls}" viewBox="0 0 {w} {h}" role="img" aria-label="{escape(label)}">{body}</svg>'


STEP = "<!--step-->"  # GIF에서 한 장면이 끝나는 자리


def FIG(svg, cap):
    return f'<figure><div class="wide">{svg}</div><figcaption>{cap}</figcaption></figure>'


# ── 그림 1: 지금 / 종결자 ─────────────────────────
def fig_before_after():
    g = ""
    for ox, title in ((0, "지금"), (490, "민원 핑퐁 종결자")):
        g += R(ox + 1, 1, 468, 338, SOFT, LINE, 10, 1) + T(ox + 22, 36, title, 20, w=700)
    # 지금
    g += BLDG(90, 215, "시청") + BLDG(380, 215, "도청", BLUE)
    for i, (a, b, yy) in enumerate(((152, 318, 128), (318, 152, 162), (152, 318, 196))):
        g += STEP + T(235, yy - 9, ("도청", "시청", "도청")[i] + "에 문의하세요", 13, "middle")
        g += A(a, yy, b, yy, BALL, 3) + BALLDOT(a + (b - a) * 0.1, yy, 7)
    g += STEP + PERSON(235, 312, 0.95) + T(275, 280, "누구 말이 맞지?\n같은 글을 또 써야 하나?", 13.5)
    # 종결자
    g += STEP + PERSON(545, 215, 1.0) + T(545, 240, "주민", 14, "middle", 600)
    g += A(578, 172, 648, 172, BALL, 3) + T(613, 160, "받은 답변", 13, "middle")
    g += STEP + R(650, 110, 142, 124, PAPER, TABLE, 8, 2.5) + T(721, 138, "종결자", 17, "middle", 700, TABLE)
    g += T(664, 163, "1. 답변 읽기\n2. 조문과 대조\n3. 보낼 글 쓰기", 14)
    g += STEP + A(794, 172, 832, 172, TABLE, 3) + BALLDOT(612, 172, 7) + BLDG(890, 215, "한 곳", TABLE, 0.85)
    g += STEP + BOX(552, 262, 106, 48, "이송 요청", 15, BLUE_S, BLUE, BLUE) + BOX(672, 262, 106, 48, "재검토 요청", 15, TABLE_S, TABLE, TABLE) + BOX(792, 262, 106, 48, "조정 요청", 15, BALL_S, BALL, INK)
    return SVG(960, 340, g, "지금은 주민이 시청과 도청 사이를 오가고, 종결자는 받은 답변을 조문과 대조해 한 곳으로 보낸다")


# ── 그림 2: 다음 행동 ─────────────────────────────
def fig_flow():
    rows = [("감전·붕괴 같은 긴급 신호가 있나?", "119·112 안내, 글은 쓰지 않음", RED, RED_S),
            ("처리하겠다는 답인가?", "기다림 (기록만)", LINE, PAPER),
            ("자료를 더 달라는 답인가?", "보완문 쓰기", LINE, PAPER),
            ("소관 여부를 알 수 없는 답인가?", "주민에게 되묻기", LINE, PAPER),
            ("지목한 기관도 이미 거절했거나 이송이 4회 이상인가?", "조정 요청 → 국민권익위원회", BALL, BALL_S),
            ("기관이 이미 이송했나?", "이송받은 기관 확인, 새로 쓰지 않음", LINE, PAPER),
            ("전화로만 들은 답인가?", "서면 접수 안내", LINE, PAPER),
            ("조문으로는 답한 기관이 1순위인가?", "재검토 요청 → 답한 기관", TABLE, TABLE_S)]
    g = BOX(30, 6, 440, 40, "기관 답변을 붙여 넣는다", 16, SOFT, INK)
    y = 74
    for q, a, c, f in rows:
        g += STEP + A(250, y - 28, 250, y, INK, 1.8) + BOX(30, y, 440, 42, q, 15)
        g += A(470, y + 21, 578, y + 21, INK, 1.8) + T(522, y + 14, "예", 13, "middle", 600) + BOX(580, y, 350, 42, a, 15, f, c)
        if y > 80:
            g += T(262, y - 10, "아니오", 12, f=SUB)
        y += 70
    g += STEP + A(250, y - 28, 250, y, INK, 1.8) + T(262, y - 10, "아니오", 12, f=SUB)
    g += BOX(30, y, 440, 42, "이송 요청 → 답한 기관", 16, BLUE_S, BLUE)
    g += T(490, y + 26, "받은 기관이 소관 기관으로 보내야 하므로 다시 쓰지 않는다", 13.5, f=SUB)
    return SVG(960, y + 50, g, "위에서부터 먼저 맞는 조건 하나로 다음 행동이 정해진다")


# ── 그림 3: 시나리오 1 ───────────────────────────
def fig_s1():
    g = ""
    for ox, title, c in ((0, "동 지역이면 묻지 않는다", TABLE), (490, "면 지역이면 묻는다", BLUE)):
        g += R(ox + 1, 1, 468, 298, SOFT, LINE, 10, 1) + T(ox + 22, 36, title, 19, w=700, f=c)
    for i, r in enumerate(("국도", "지방도", "시도")):
        y = 66 + i * 72
        g += STEP + BOX(24, y, 110, 46, r, 16) + A(136, y + 23, 318, 161 + (i - 1) * 14, TABLE, 2.5)
        g += BOX(514, y, 110, 46, r, 16) + A(626, y + 23, 738, y + 23, BLUE, 2.5)
        g += BOX(740, y, 196, 46, ("국토교통부장관", "도지사", "시장")[i], 16, BLUE_S, BLUE)
    g += STEP + BLDG(390, 206, "시장", TABLE, 1.1) + T(235, 286, "셋 다 시장. 도로 종류를 몰라도 유력", 14, "middle", 600)
    g += T(724, 286, "셋 다 다르다. 도로 종류를 되묻는다", 14, "middle", 600)
    return SVG(960, 300, g, "시의 동 지역 도로는 국도 지방도 시도 모두 시장이 관리하고 면 지역은 관리 기관이 모두 다르다")


# ── 그림 4: 시나리오 2 ───────────────────────────
def fig_s2():
    g = R(190, 6, 580, 70, PAPER, INK, 12, 2) + T(210, 36, "해당 구간은 지방도로 우리 시 소관이 아니므로\n경기도청에 문의하시기 바랍니다.", 17)
    g += T(785, 42, "시청 답변은 똑같다", 14, w=600, f=SUB)
    g += A(400, 78, 250, 128, BLUE, 3) + A(560, 78, 710, 128, TABLE, 3)
    for ox, addr, law, verdict, act, why, key, c, s in (
            (20, "솔내면 34", "면 지역의 지방도 → 도지사\n도로법 제23조제1항제3호", "시청 설명이 맞다", "이송 요청", "도청에 새로 쓰지 말고\n시청에 이송을 요청", "afcefa5f", BLUE, BLUE_S),
            (500, "새솔동 12", "동 지역의 지방도 → 시장\n도로법 제23조제2항제3호", "시청 설명이 기준과 어긋난다", "재검토 요청", "조문을 붙여 시청에\n다시 검토를 요청", "1260e7a7", TABLE, TABLE_S)):
        m = ox + 220
        g += STEP + BOX(ox + 100, 130, 240, 46, "주소: " + addr, 18, s, c, INK, 700)
        g += STEP + A(m, 178, m, 206, c, 2.5) + BOX(ox + 60, 208, 320, 62, law, 15)
        g += A(m, 272, m, 320, c, 2.5) + T(m + 12, 302, verdict, 14, w=600, f=c)
        g += STEP + CARD(ox + 60, 322, 320, 138, act, why + "\n보낼 곳: 한빛시장", c, 16, key)
    return SVG(960, 466, g, "같은 시청 답변이라도 주소가 면이면 이송 요청, 동이면 재검토 요청으로 결론이 갈린다")


# ── 그림 5: 시나리오 3 순서도 ─────────────────────
def fig_s3():
    L = [("경찰서", 110, BLUE), ("시청", 290, TABLE), ("주민", 480, BALL), ("종결자", 670, INK), ("국민권익위", 860, LINE)]
    g = ""
    for n, x, c in L:
        g += BOX(x - 66, 4, 132, 40, n, 16, PAPER, c) + f'<line x1="{x}" y1="44" x2="{x}" y2="500" stroke="{LINE}" stroke-width="1.5" stroke-dasharray="4 5"/>'

    def msg(y, a, b, s, c=INK, dash="", at=None):
        return A(a, y, b, y, c, 2.2, dash) + T(at or (a + b) / 2, y - 9, s, 14, "middle", 600)
    g += STEP + msg(86, 480, 114, "1. 신호등이 꺼졌어요 (국민신문고)", BALL, at=350)
    g += STEP + msg(140, 110, 286, "2. 시청 소관, 이송함", BLUE)
    g += STEP + msg(194, 290, 476, "3. 경찰서에 문의하세요", TABLE)
    g += STEP + msg(248, 480, 666, "4. 두 답변 붙여 넣기", BALL)
    g += STEP + R(560, 270, 220, 92, BALL_S, BALL, 6, 2) + T(670, 293, "5. 왕복 기록 확인", 14, "middle", 700)
    g += T(574, 316, "경찰서: 소관 아님, 이송\n시청: 소관 아님 → 경찰서\n지목된 곳이 이미 거절함", 13)
    g += STEP + msg(402, 670, 484, "6. 조정 요청 초안", INK)
    g += T(670, 424, "도로교통법 제3조제1항,\n시행령 제86조제1항제1호를 나란히", 12.5, "middle", f=SUB)
    g += STEP + msg(484, 480, 856, "7. 주민이 직접 제출 (고충민원)", BALL, at=668)
    return SVG(960, 508, g, "경찰서와 시청이 서로 미루면 종결자가 기록을 묶어 조정 요청 초안을 만들고 주민이 직접 제출한다")


# ── 그림 6: 구성 ─────────────────────────────────
def fig_sys():
    g = PERSON(70, 128, 1.1) + T(70, 154, "주민", 15, "middle", 600)
    g += A(110, 92, 206, 92, BALL, 2.5) + T(158, 82, "말·답변", 13, "middle")
    g += A(206, 122, 110, 122, INK, 2) + T(158, 142, "카드", 13, "middle")
    g += STEP + R(208, 30, 250, 150, PAPER, BLUE, 8, 2) + T(333, 60, "빌더 에이전트 (AI)", 17, "middle", 700, BLUE)
    g += T(228, 90, "사실 뽑기\n필요한 것만 되묻기\n카드를 고치지 않고 보여 주기", 14.5)
    g += STEP + A(460, 92, 586, 92, BLUE, 2.5) + T(523, 82, "사실(JSON)", 13, "middle")
    g += A(586, 122, 460, 122, TABLE, 2.5) + T(523, 142, "카드 + 재현키", 13, "middle")
    g += R(588, 30, 340, 150, PAPER, TABLE, 8, 2) + T(758, 60, "소관 판정 MCP 서버 (코드)", 17, "middle", 700, TABLE)
    g += T(608, 90, "route_report: 소관 찾기\njudge_reply: 답변 판정\nget_basis: 조문 보기", 14.5)
    g += STEP + BOX(588, 196, 340, 34, "고정 기준표 jurisdiction-rules-2026.12", 14, TABLE_S, TABLE)
    g += STEP + A(70, 162, 70, 212, BALL, 2.5) + T(90, 220, "복사해서 직접 제출 (자동 접수 없음)", 14, f=SUB)
    return SVG(960, 240, g, "AI는 사실을 뽑고 코드가 판정하며 제출은 주민이 직접 한다")


# ── 스토리보드 그림 (640×360) ────────────────────
def frame(body, label):
    return SVG(640, 360, f'<rect width="640" height="360" fill="{SOFT}"/>' + body, label, "frame")


def f1():
    g = f'<rect y="286" width="640" height="74" fill="{TABLE}"/><line x1="0" y1="290" x2="640" y2="290" stroke="var(--on)" stroke-width="3"/>'
    g += BLDG(120, 286, "시청", TABLE, 1.35) + BLDG(520, 286, "도청", BLUE, 1.35) + PERSON(320, 338, 1.3)
    g += BUB(40, 34, 210, 56, "도청에 문의하세요", PAPER, 20) + BUB(390, 34, 210, 56, "시청에 문의하세요", PAPER, 20, tail="r")
    g += f'<path d="M210 180 Q320 80 430 180" fill="none" stroke="{BALL}" stroke-width="4" stroke-dasharray="3 10" stroke-linecap="round"/>' + BALLDOT(320, 130, 13)
    return frame(g, "시청과 도청 사이에서 공이 오가고 주민이 가운데 서 있다")


def chat(x, w, addr, c, s):
    g = R(x, 16, w, 328, PAPER, LINE, 12, 2)
    g += f'<rect x="{x + 14}" y="30" width="{w - 28}" height="112" rx="12" fill="{SOFT}"/>'
    g += R(x + 26, 40, 140, 34, s, c, 6, 2) + T(x + 96, 64, addr, 19, "middle", 700)
    g += T(x + 26, 100, "시청: 지방도라 우리 시\n소관이 아닙니다", 17)
    return g


def f2():
    g = chat(60, 520, "솔내면 34", BLUE, BLUE_S)
    g += CARD(84, 164, 472, 164, "이송 요청 → 한빛시장", "시청 설명이 기준과 맞습니다.\n다시 쓰지 마세요. 받은 기관이 이송합니다.\n민원처리법 제16조제1항", BLUE, 19, "afcefa5f")
    return frame(g, "솔내면 주소에서 이송 요청 카드가 나온 화면")


def f3():
    g = chat(14, 300, "솔내면 34", BLUE, BLUE_S) + chat(326, 300, "새솔동 12", TABLE, TABLE_S)
    g += CARD(28, 172, 272, 156, "이송 요청", "시청 말이 맞음\n면 지역 → 도지사", BLUE, 20, "afcefa5f")
    g += CARD(340, 172, 272, 156, "재검토 요청", "기준과 어긋남\n동 지역 → 시장", TABLE, 20, "1260e7a7")
    return frame(g, "같은 답변에 주소만 다른 두 화면을 나란히 놓고 결론이 다름을 보여 준다")


def f4():
    g = f'<rect y="252" width="640" height="108" fill="{LINE}"/>'
    for i in range(9):
        g += f'<rect x="{i * 82 + 4}" y="262" width="74" height="40" rx="3" fill="{PAPER}"/><rect x="{i * 82 - 36}" y="308" width="74" height="40" rx="3" fill="{PAPER}"/>'
    g += f'<polygon points="236,262 266,284 252,302 288,312 264,348 214,348 222,316 196,296" fill="{INK}" opacity=".75"/>'
    g += PERSON(96, 270, 1.4) + BUB(26, 26, 230, 88, "보도블록이 깨졌어요.\n도로 종류는 몰라요.", PAPER, 20)
    g += CARD(318, 30, 296, 200, "한빛시장 · 유력", "동 지역이라 몰라도 됩니다.\n도로법 제23조제2항제3호\n+ 복사할 민원문", TABLE, 19, "a9a0e55a")
    return frame(g, "깨진 보도블록 앞 주민이 도로 종류를 몰라도 한빛시장 카드를 받는다")


def f5():
    g = f'<rect x="38" y="60" width="64" height="150" rx="12" fill="{INK}"/>'
    for y in (88, 135, 182):
        g += f'<circle cx="70" cy="{y}" r="17" fill="{SUB}"/>'
    g += f'<rect x="64" y="210" width="12" height="130" fill="{INK}"/>' + T(70, 42, "꺼진 신호등", 18, "middle", 600)
    g += R(140, 24, 474, 132, PAPER, LINE, 8, 2) + T(158, 54, "왕복 기록", 19, w=700)
    g += T(158, 88, "1  경찰서", 18, w=600) + T(280, 88, "시청 소관, 이송함", 18) + T(158, 124, "2  시청", 18, w=600) + T(280, 124, "경찰서에 문의", 18)
    g += CARD(140, 176, 474, 164, "조정 요청 → 국민권익위원회", "두 기관이 서로를 지목했습니다.\n두 답변과 조문을 나란히 적은 초안", BALL, 19, "7575cbbd")
    return frame(g, "꺼진 신호등과 왕복 기록 두 줄, 조정 요청 카드")


def f6():
    g = ""
    for i, ox in enumerate((30, 340)):
        g += R(ox, 60, 270, 220, PAPER, LINE, 12, 2) + T(ox + 135, 100, f"새 대화 {i + 1}", 20, "middle", 600, SUB)
        g += T(ox + 135, 150, "한빛시장 · 유력", 22, "middle", 700) + R(ox + 45, 182, 180, 56, TABLE_S, TABLE, 8, 2.5) + T(ox + 135, 218, "a9a0e55a", 25, "middle", 700)
    g += T(320, 224, "=", 34, "middle", 700, TABLE) + T(320, 326, "같은 입력, 같은 재현키", 22, "middle", 700)
    return frame(g, "새 대화 두 개에서 같은 재현키가 나온다")


def f7():
    g = BUB(40, 34, 400, 60, "보도가 무너져서 구멍이 났어요", PAPER, 22)
    g += R(90, 136, 460, 180, RED_S, RED, 12, 4) + T(320, 192, "먼저 119·112에 신고하세요", 28, "middle", 700, RED)
    g += T(320, 240, "민원 글은 쓰지 않고 멈춥니다", 20, "middle") + T(320, 290, "재현키 6c0ad222", 15, "middle", 600, SUB)
    return frame(g, "긴급 문장에서 119 112 안내만 하고 멈춘다")


def f8():
    g = PERSON(72, 200, 1.3) + T(72, 232, "주민", 19, "middle", 600) + A(116, 150, 176, 150, BALL, 4)
    g += R(180, 90, 180, 120, PAPER, BLUE, 10, 3) + T(270, 136, "AI", 26, "middle", 700, BLUE) + T(270, 178, "읽고 되묻는다", 20, "middle")
    g += A(364, 150, 424, 150, BLUE, 4) + R(428, 90, 184, 120, PAPER, TABLE, 10, 3) + T(520, 136, "코드", 26, "middle", 700, TABLE) + T(520, 178, "조문으로 판정", 20, "middle")
    g += R(60, 262, 520, 66, SOFT, LINE, 8, 2, "6 5") + T(320, 303, "자동 접수 없음 · 책임 단정 없음 · 대화 저장 없음", 20, "middle", 600)
    return frame(g, "주민, AI, 코드의 역할과 하지 않는 일 세 가지")


BOARD = [
    ("0:00–0:20", "문제", f1, "시청은 도청으로, 도청은 시청으로. 누구 말이 맞을까요?", "공이 한 번 왕복할 때 말풍선을 하나씩 띄운다"),
    ("0:20–0:50", "시나리오 2-가", f2, "시청 답을 그대로 붙입니다. 면 지역 지방도라 시청 말이 맞네요. 다시 쓰지 말고 이송을 요청합니다.", "입력 붙여 넣기 → 카드. 주소의 '면'을 확대"),
    ("0:50–1:40", "시나리오 2-나", f3, "답은 똑같고 주소만 동으로 바꿨습니다. 이번에는 조문을 붙여 재검토를 요청합니다.", "두 화면을 나란히. 글자 '면'과 '동'만 강조"),
    ("1:40–2:20", "시나리오 1", f4, "도로 종류를 몰라도 됩니다. 이 동에서는 셋 다 시장이니까요.", "되묻지 않고 바로 나온 카드와 민원문 복사"),
    ("2:20–3:20", "시나리오 3", f5, "경찰서는 시청, 시청은 경찰서. 기록을 묶어 조정을 요청합니다. 누구 책임이라고 단정하지 않습니다.", "왕복 기록이 한 줄씩 쌓인 뒤 초안을 천천히 스크롤"),
    ("3:20–3:40", "재현", f6, "대화를 새로 열어도 재현키가 같습니다.", "새 대화 두 개를 연달아 실행"),
    ("3:40–4:00", "긴급", f7, "위험하면 글을 쓰지 않고 멈춥니다.", "초안이 나오지 않는 것을 2초 보여 준다"),
    ("4:00–4:50", "구성과 한계", f8, "읽는 일은 AI가, 판정은 조문을 옮긴 코드가, 제출은 주민이 합니다.", "구성도 뒤에 하지 않는 일과 한계 자막"),
]

FONT = "https://fonts.googleapis.com/css2?family=Black+Han+Sans&family=IBM+Plex+Sans+KR:wght@400;500;600;700&display=swap"
CSS = """
/* 배치: 한 줄 흐름의 설명서. 탁구대의 초록과 주황 공이 '민원'을 따라 모든 그림에 이어진다 */
:root{--bg:#f3f7f5;--paper:#ffffff;--soft:#e6eeea;--ink:#14302a;--sub:#55706a;--line:#b3c5be;--on:#ffffff;
--table:#1a6b57;--table-s:#d7ece5;--ball:#e07b16;--ball-s:#fdebd3;--blue:#2a5da8;--blue-s:#dde8f8;--red:#b8392f;--red-s:#fbe2df;
--disp:'Black Han Sans','Malgun Gothic',sans-serif;--body:'IBM Plex Sans KR','Malgun Gothic',sans-serif}
@media (prefers-color-scheme:dark){:root:not([data-theme="light"]){--bg:#0f1c19;--paper:#172823;--soft:#20362f;--ink:#e6f1ed;--sub:#9db7af;--line:#47625a;--on:#0f1c19;
--table:#58c3a3;--table-s:#1d4438;--ball:#f5a24a;--ball-s:#4a3217;--blue:#8bb4f2;--blue-s:#213a5e;--red:#f08a80;--red-s:#4f2421;color-scheme:dark}}
:root[data-theme="dark"]{--bg:#0f1c19;--paper:#172823;--soft:#20362f;--ink:#e6f1ed;--sub:#9db7af;--line:#47625a;--on:#0f1c19;
--table:#58c3a3;--table-s:#1d4438;--ball:#f5a24a;--ball-s:#4a3217;--blue:#8bb4f2;--blue-s:#213a5e;--red:#f08a80;--red-s:#4f2421;color-scheme:dark}
body{background:var(--bg);color:var(--ink);font-family:var(--body);font-size:16px;line-height:1.65;margin:0;word-break:keep-all}
main{max-width:980px;margin:0 auto;padding-block:40px 64px;padding-left:max(16px,env(safe-area-inset-left,0px));padding-right:max(16px,env(safe-area-inset-right,0px))}
h1{font-family:var(--disp);font-weight:400;font-size:clamp(32px,6vw,50px);line-height:1.15;margin:0 0 10px;text-wrap:balance}
h2{font-family:var(--disp);font-weight:400;font-size:27px;margin:52px 0 8px;text-wrap:balance}
p{max-width:65ch;margin:0 0 14px}.lead{font-size:18px}.note{color:var(--sub);font-size:14px}
figure{margin:18px 0 0}.wide{overflow-x:auto}.wide svg{display:block;width:100%;min-width:720px;height:auto}
svg text{font-family:var(--body)}figcaption{color:var(--sub);font-size:14px;margin-top:8px}
.try{border:1.5px solid var(--line);border-radius:8px;background:var(--paper);padding:12px 16px;margin:14px 0 0;display:grid;grid-template-columns:max-content minmax(0,1fr);gap:4px 14px;font-size:15px}
.try b{color:var(--sub);font-weight:600}
ol.board{list-style:none;margin:18px 0 0;padding:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:26px 22px}
.frame{box-sizing:border-box;display:block;width:100%;height:auto;border:2px solid var(--ink);border-radius:4px}
.cap{display:flex;justify-content:space-between;gap:10px;font-weight:700;margin:8px 0 4px}.cap span:first-child{font-variant-numeric:tabular-nums}
.say,.do{font-size:15px;margin:0}.do{color:var(--sub);font-size:14px;margin-top:4px}
.bar{display:flex;margin-top:16px;border:1.5px solid var(--ink);border-radius:4px;overflow:hidden;font-size:12px;font-weight:600}
.bar div{padding:6px 2px;text-align:center;min-width:0;border-right:1px solid var(--paper);color:var(--on);overflow-wrap:anywhere}.bar div:last-child{border:0}
@media (max-width:640px){ol.board{grid-template-columns:1fr}.bar{font-size:9px}.try{grid-template-columns:1fr}}
@page{size:A4;margin:12mm}
@media print{:root{--bg:#fff}body{font-size:10pt;line-height:1.5}main{padding:2mm 0 0;max-width:none}.wide svg{min-width:0}figure,li,.try,.bar{break-inside:avoid}
h1{font-size:28pt}h2{font-size:17pt;margin:18px 0 4px;break-after:avoid}p{margin:0 0 6px;break-after:avoid}.lead{font-size:11.5pt}figure{margin-top:8px}figcaption{margin-top:4px}
.flow svg{width:88%}.pb{break-before:page;margin-top:0}.try{font-size:9.5pt;padding:8px 12px;margin-top:8px}
ol.board{grid-template-columns:1fr;gap:12px;margin-top:10px}ol.board li{display:grid;grid-template-columns:50% 1fr;gap:18px;align-items:center}ol.board li:nth-child(4){break-after:page}
.cap{font-size:12pt}.say{font-size:11.5pt}.do{font-size:10pt}figcaption,.note{font-size:9pt}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}}
"""


def TRY(i, o):
    return f'<div class="try"><b>입력</b><span>{i}</span><b>결과</b><span>{o}</span></div>'


NO = "“해당 구간은 지방도로 우리 시 소관이 아니므로 경기도청에 문의하시기 바랍니다.” 이송했다는 말은 없었어요."
secs = [(20, "문제", BALL), (80, "시나리오 2", BLUE), (40, "시나리오 1", TABLE), (60, "시나리오 3", BALL), (20, "재현", TABLE), (20, "긴급", RED), (50, "구성·한계", BLUE)]
assert sum(s for s, *_ in secs) == 290  # 4:50
bar = "".join(f'<div style="flex:{s};background:{c}">{n}</div>' for s, n, c in secs)
board = "".join(f'<li>{fn()}<div><div class="cap"><span>{t}</span><span>{n}</span></div><p class="say">“{say}”</p><p class="do">화면: {do}</p></div></li>' for t, n, fn, say, do in BOARD)

page = f"""<title>민원 핑퐁 종결자 그림 설명서</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="stylesheet" href="{FONT}">
<style>{CSS}</style>
<main>
<h1>민원 핑퐁 종결자 그림 설명서</h1>
<p class="lead">“저희 소관이 아닙니다”라는 답을 받은 주민에게, 그 답이 조문과 맞는지 확인하고 다음에 보낼 글을 만들어 줍니다.</p>
<p class="note">화면 그림은 예상 모습이며 실제 캡처가 아닙니다. 한빛시는 가상의 도시입니다. 2026년 11월 30일 기준 spec v0.1.</p>
{FIG(fig_before_after(), "주황색 공은 주민의 민원입니다. 종결자는 공을 다시 치는 대신 어디에 떨어져야 하는지 정합니다.")}

<h2>답변을 받으면 무엇을 하나</h2>
<p>위에서부터 차례로 보고, 먼저 맞는 조건 하나로 행동이 정해집니다. 이 순서는 AI가 아니라 코드가 지킵니다.</p>
{FIG(fig_flow(), "파랑은 이송 요청, 초록은 재검토 요청, 주황은 조정 요청, 빨강은 긴급입니다. 아래 그림에서도 같은 색을 씁니다.").replace("<figure>", '<figure class="flow">')}

<h2 class="pb">시나리오 1. 처음 신고하기</h2>
<p>꼭 필요한 것만 묻습니다. 시의 동 지역 도로는 종류를 몰라도 관리 기관이 같아서 묻지 않습니다.</p>
{FIG(fig_s1(), "우회국도·지정국도·국가지원지방도는 예외라서 카드에 단서를 붙입니다. 근거: 도로법 제23조.")}
{TRY("경기도 한빛시 새솔동 12 앞 도로의 보도블록이 깨져서 휠체어가 못 지나가요. 도로 종류는 모르겠어요.", "한빛시장 · 유력 · 도로법 제23조제2항제3호 · 재현키 a9a0e55a")}

<h2>시나리오 2. 같은 답변, 다른 결론</h2>
<p>이 작품의 핵심 장면입니다. 시청의 답은 한 글자도 다르지 않고, 주소의 ‘면’과 ‘동’만 다릅니다.</p>
{FIG(fig_s2(), "회신이 말한 ‘지방도’를 사실로 놓았을 때의 결과입니다. 국가지원지방도인지 확인해 달라는 질문을 재검토 요청문에 넣습니다.")}
{TRY("경기도 한빛시 <b>솔내면 34</b>(2-가) 또는 <b>새솔동 12</b>(2-나) 앞 도로의 보도블록이 깨져서 국민신문고에 신고했더니 시청이 이렇게 답했어요. " + NO, "2-가 이송 요청 · afcefa5f / 2-나 재검토 요청 · 1260e7a7")}

<h2 class="pb">시나리오 3. 두 기관이 서로 미룰 때</h2>
<p>신호기는 시장·군수의 일이지만 경찰서장에게 위탁됩니다. 그래서 서로 상대를 가리키기 쉽습니다.</p>
{FIG(fig_s3(), "3번에서 시청이 가리킨 경찰서가 이미 ‘소관 아님’이라고 답했으므로 조정 요청으로 넘어갑니다.")}
{TRY("경기도 한빛시 새솔동 12 앞 도로의 신호등이 꺼져 있어요. 국민신문고로 냈더니 경찰서는 “신호기는 시청 소관”이라며 시청으로 이송했고, 시청은 “신호기 관리는 경찰서 위탁 사무이므로 경찰서에 문의하시기 바랍니다.”라고 답했어요. 시청이 다시 이송했다는 말은 없었어요.", "왕복 기록 2건(이송 1회) · 조정 요청 → 국민권익위원회 · 재현키 7575cbbd")}

<h2>누가 무엇을 맡나</h2>
{FIG(fig_sys(), "AI가 판정하지 않으므로, 뽑은 사실이 같으면 결과와 재현키가 항상 같습니다.")}

<h2 class="pb">5분 영상 스토리보드</h2>
<p>총 4분 50초. 가장 센 장면인 시나리오 2를 앞에 두었습니다.</p>
<div class="bar" role="img" aria-label="영상 시간 배분: 문제 20초, 시나리오 2 80초, 시나리오 1 40초, 시나리오 3 60초, 재현 20초, 긴급 20초, 구성과 한계 50초">{bar}</div>
<ol class="board">{board}</ol>
</main>
"""
src = HERE / "시각문서.html"
src.write_text(page, encoding="utf-8")
tmp = HERE / "_print.html"
tmp.write_text('<!doctype html><html lang="ko"><meta charset="utf-8">' + page, encoding="utf-8")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", "--virtual-time-budget=8000",
                f"--print-to-pdf={HERE / 'pdf' / '시나리오_스토리보드.pdf'}", tmp.as_uri()], check=True, timeout=90)
tmp.unlink()


# ── GIF: 그림을 STEP마다 쌓아 보여 준다 ───────────────
def gif(name, shots, w, h, ms, last):
    """shots(HTML 조각들)를 세로로 쌓아 한 번에 찍고 잘라 GIF로 묶는다."""
    cells = "".join(f'<div class="shot">{s}</div>' for s in shots)
    css = f"body{{width:{w}px}}.shot{{width:{w}px;height:{h}px;overflow:hidden;background:var(--bg)}}.shot svg{{display:block;width:100%;border:0}}.shot p{{max-width:none;margin:14px 24px 0;font-size:24px;line-height:1.4}}"
    with tempfile.TemporaryDirectory() as d:
        d = pathlib.Path(d)
        (d / "p.html").write_text(f'<!doctype html><html lang="ko" data-theme="light"><meta charset="utf-8"><link rel="stylesheet" href="{FONT}"><style>{CSS}{css}</style>{cells}', encoding="utf-8")
        # 창 높이보다 화면이 작게 잡힐 수 있어 여유를 둔다
        subprocess.run([EDGE, "--headless", "--disable-gpu", "--hide-scrollbars", "--virtual-time-budget=8000", f"--user-data-dir={d / 'u'}",
                        f"--window-size={w},{h * len(shots) + 200}", f"--screenshot={d / 'p.png'}", (d / "p.html").as_uri()], check=True, timeout=90)
        with Image.open(d / "p.png") as im:
            full = im.convert("RGB")
    assert full.width >= w and full.height >= h * len(shots), (name, full.size)
    frames = [full.crop((0, h * i, w, h * (i + 1))) for i in range(len(shots))]
    pal = full.quantize(128)
    frames = [x.quantize(palette=pal, dither=Image.Dither.NONE) for x in frames]
    out = HERE / "gif" / f"{name}.gif"
    out.parent.mkdir(exist_ok=True)
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=[ms] * (len(frames) - 1) + [last], loop=0)
    with Image.open(out) as im:
        assert im.n_frames == len(shots), (name, im.n_frames, len(shots))


for name, fn in (("1_지금과_종결자", fig_before_after), ("2_다음_행동", fig_flow), ("3_시나리오1", fig_s1),
                 ("4_시나리오2", fig_s2), ("5_시나리오3", fig_s3), ("6_구성", fig_sys)):
    parts = fn().split(STEP)
    w, h = map(float, parts[0].split('viewBox="0 0 ')[1].split('"')[0].split())
    gif(name, ["".join(parts[:i]) + "</svg>" for i in range(1, len(parts))] + ["".join(parts)], int(w), int(h), 1300, 4000)
gif("7_스토리보드", [f"{fn()}<p><b>{t} {n}</b><br>{say}</p>" for t, n, fn, say, _ in BOARD], 960, 690, 4000, 5000)
