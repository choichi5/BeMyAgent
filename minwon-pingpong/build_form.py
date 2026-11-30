"""제안서.md → 공식 양식 모양 PDF. 사용: python build_form.py"""
import pathlib
import re
import subprocess
import sys

try:
    from markdown_it import MarkdownIt
    render = MarkdownIt().render
except ImportError:  # 설치하지 않아도 제안서가 쓰는 문법(문단, 목록, 굵게)은 만든다
    def render(body):
        out, open_ = [], None
        for line in body.splitlines():
            item = re.match(r"(-|\d+\.) (.*)", line)
            tag = None if not item else "ul" if item[1] == "-" else "ol"
            if open_ and tag != open_:
                out.append(f"</{open_}>")
            if tag and tag != open_:
                out.append(f"<{tag}>")
            open_ = tag
            text = item[2] if item else line.strip()
            text = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", text.replace("&", "&amp;").replace("<", "&lt;"))
            if text:
                out.append(f"<li>{text}</li>" if tag else f"<p>{text}</p>")
        return "".join(out + ([f"</{open_}>"] if open_ else []))

HERE = pathlib.Path(__file__).parent
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
CSS = """@page{size:A4;margin:13mm 14mm}body{font-family:'Malgun Gothic',sans-serif;font-size:9pt;line-height:1.5;color:#111;margin:0}
h1{font-size:16pt;text-align:center;margin:0 0 6px}.n{font-size:8.4pt;color:#333;margin:0 0 7px}.n div{margin:1px 0}
table{border-collapse:collapse;width:100%;table-layout:fixed}td{border:1px solid #777;padding:5px 8px;vertical-align:top}
tr{break-inside:avoid}td.h{width:21%;background:#eee;font-weight:700}.g{color:#666;font-size:8.2pt}p{margin:0 0 4px}ul,ol{margin:0 0 4px;padding-left:17px}li{margin:0}
td p:last-child,td ul:last-child{margin-bottom:0}"""
text = re.sub(r"<!--.*?-->", "", (HERE / "제안서.md").read_text(encoding="utf-8"), flags=re.S)
rows = ""
for sec in re.split(r"^## ", text, flags=re.M)[1:]:
    head, body = sec.split("\n", 1)
    body = re.sub(r"^\s*(※.*)\n", "", body) if body.lstrip().startswith("※") else body
    guide = re.search(r"^※.*$", sec, flags=re.M)
    g = f"<div class=g>{guide.group()}</div>" if guide else ""
    rows += f"<tr><td class=h>{head}</td><td>{g}{render(body)}</td></tr>"
html = f"""<!doctype html><html lang=ko><meta charset=utf-8><title>기획(제안)서 - 민원 핑퐁 종결자</title><style>{CSS}</style>
<h1>2026 비 마이 에이전트 공모전 기획(제안)서</h1><div class=n><div>· 작성한 뒤 PDF로 저장해 공모전 페이지에 제출합니다.</div>
<div>· 비밀번호, API 키, 토큰은 적지 마세요.</div><div>· 외부 코드·데이터·도구 사용 내역과 기존 작품의 개선 내용은 증빙·설명 자료(PDF)로 따로 냅니다.</div></div>
<table>{rows}</table></html>"""
out = HERE / "pdf" / "NoSlopPlz_기획서_민원핑퐁종결자.pdf"
tmp = out.with_suffix(".html")
tmp.write_text(html, encoding="utf-8")
subprocess.run([EDGE, "--headless", "--disable-gpu", "--no-pdf-header-footer", f"--print-to-pdf={out}", tmp.as_uri()], check=True, timeout=90)
tmp.unlink()
