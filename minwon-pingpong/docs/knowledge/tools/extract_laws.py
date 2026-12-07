"""보관한 공식 HTML 14종에서 Knowledge용 TXT를 만든다. 서버 코드와 무관한 자료 준비 도구."""
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZIP_DEFLATED


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "official" / "2026-12-06"
DEST = ROOT / "laws-0.2.0"
ARCHIVE = ROOT / "법령_Knowledge준비14종_2026-12-06.zip"
VOID = set("area base br col embed hr img input link meta param source track wbr".split())
BLOCK = {"p", "div", "br", "tr", "li"}
UI_IMAGES = {"brn-fold.svg", "btn_adminRuleOpen.svg", "ico-dot.svg", "btn_more_bu.gif"}


def compact(text):
    return re.sub(r"\s+", "", text)


class LawText(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []
        self.active = None
        self.nodes = []
        self.article_ids = []
        self.ui_images = 0
        self.inline_images = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get("class", "").split()
        inside = any(a.get("id") == "conScroll" for _, a in self.stack)
        kind = ("supplement" if tag == "div" and attrs.get("id") == "arDivArea"
                else "article" if tag == "div" and "lawcon" in classes
                else "heading" if tag == "p" and "gtit" in classes else None)
        if inside and kind and self.active is None:
            self.active = {"kind": kind, "depth": len(self.stack), "raw": [], "text": [], "markers": []}
            self.nodes.append(self.active)
        if self.active:
            if tag == "img":
                src = attrs.get("src", "")
                if src.rsplit("/", 1)[-1] in UI_IMAGES:
                    self.ui_images += 1
                else:
                    assert re.fullmatch(r"/LSW/flDownload.do\?flSeq=\d+", src), attrs
                    url = "https://www.law.go.kr" + src
                    marker = f"[원문 이미지: {url} — 이미지 내용은 TXT에 포함되지 않음]"
                    self.active["text"].append("\n" + marker + "\n")
                    self.active["markers"].append(marker)
                    self.inline_images.append({"url": url, "section": self.active["kind"]})
            if tag == "input" and attrs.get("name") == "joNoList":
                self.article_ids.append(attrs["id"])
            if tag in BLOCK:
                self.active["text"].append("\n")
        if tag not in VOID:
            self.stack.append((tag, attrs))

    def handle_endtag(self, tag):
        matches = [i for i, (t, _) in enumerate(self.stack) if t == tag]
        if not matches:
            return
        index = matches[-1]
        if self.active:
            if tag in BLOCK:
                self.active["text"].append("\n")
            if index == self.active["depth"]:
                self.active = None
        del self.stack[index:]

    def handle_data(self, data):
        if self.active and not any(tag in {"script", "style"} or "rule_area" in a.get("class", "").split()
                                   for tag, a in self.stack):
            self.active["raw"].append(data)
            self.active["text"].append(data)


def extract(row):
    raw = (SOURCE / row["file"]).read_bytes()
    assert sha256(raw).hexdigest() == row["sha256"], row["file"]
    parser = LawText()
    parser.feed(raw.decode("utf-8"))
    assert parser.active is None
    blocks = []
    for node in parser.nodes:
        lines = [re.sub(r"\s+", " ", line).strip() for line in "".join(node["text"]).splitlines()]
        text = "\n".join(line for line in lines if line)
        plain = text
        for marker in node["markers"]:
            plain = plain.replace(marker, "")
        assert compact(plain) == compact("".join(node["raw"])), row["file"]
        blocks.append((node["kind"], text))
    articles = [text for kind, text in blocks if kind == "article"]
    supplements = [text for kind, text in blocks if kind == "supplement"]
    assert articles and len(supplements) == 1 and compact(supplements[0]).startswith("부칙")
    assert len(articles) == len(parser.article_ids) == len(set(parser.article_ids))
    article_labels = []
    for article in articles:
        match = re.match(r"제\d+조(?:의\d+)?(?:\([^\n]*?\))?", article)
        assert match, article[:100]
        article_labels.append(match.group())
    body = "\n\n".join(text for _, text in blocks) + "\n"
    plain_body = body
    for node in parser.nodes:
        for marker in node["markers"]:
            plain_body = plain_body.replace(marker, "")
    assert compact(plain_body) == compact("".join("".join(n["raw"]) for n in parser.nodes))
    effective = row["effective"]
    header = (f"문서명: {row['name']}\n"
              f"시행일: {effective[:4]}-{effective[4:6]}-{effective[6:]}\n공포번호: {row['number']}\n"
              f"공식 출처: {row['url']}\n확인일: 2026-12-06\n"
              f"보관 원본: {row['file']}\n원본 SHA-256: {row['sha256']}\n"
              "자료 형식: 공식 HTML에서 기계 추출한 TXT 사본. 공식 배포 원본 파일이 아닙니다.\n"
              "수록 범위: 선택한 시행 버전의 본문과 부칙 중 텍스트. 별표·서식 첨부파일 자체는 포함하지 않습니다.\n"
              "이미지: 본문·부칙 내 이미지가 있으면 해당 위치에 공식 이미지 URL을 표시하며 내용은 추출하지 않습니다.\n"
              "이용 범위: 법령 확인을 돕는 참고 자료. 소관 판정과 결과 카드는 코드 도구가 담당합니다.\n"
              "--- 법령 본문·부칙 시작 ---\n\n")
    name = row["file"].replace("_공식원문.html", "_Knowledge.txt")
    data = (header + body).encode("utf-8")
    (DEST / name).write_bytes(data)
    return {"name": row["name"], "file": name, "source_file": row["file"], "source_url": row["url"],
            "effective": effective, "number": row["number"], "source_sha256": row["sha256"],
            "txt_sha256": sha256(data).hexdigest(), "bytes": len(data), "body_chars": len(body),
            "body_nonwhitespace_sha256": sha256(compact(plain_body).encode()).hexdigest(),
            "selected_nodes": len(blocks), "article_count": len(articles),
            "chapter_heading_count": sum(kind == "heading" for kind, _ in blocks),
            "first_article": article_labels[0], "last_article": article_labels[-1],
            "supplement_headers": len(re.findall(r"(?m)^부\s*칙", supplements[0])),
            "excluded_ui_images": parser.ui_images, "inline_images": parser.inline_images,
            "nonwhitespace_match": True}


def main():
    rows = json.loads((SOURCE / "manifest.json").read_text(encoding="utf-8"))["files"]
    assert len(rows) == 14
    DEST.mkdir(exist_ok=True)
    results = [extract(row) for row in rows]
    manifest = {"checked_kst": "2026-12-06", "format": "UTF-8 TXT, official HTML derivative",
                "selection": "#conScroll 안 div.lawcon, p.gtit, #arDivArea. 문서 순서 유지.",
                "normalization": "HTML 엔티티 해제, 블록 줄바꿈 및 공백 정리. 원문 이미지 URL 안내를 제외한 비공백 텍스트 불변.",
                "excluded": "스크립트·스타일·위임행정규칙 UI·메뉴·버튼·별표/서식 첨부파일. 과거 본문 버전 추가 없음.",
                "supplements": "선택한 시행 버전 페이지에 수록된 과거 개정 부칙은 원문 순서대로 포함.",
                "uploaded": False, "rag_connected": False, "files": results}
    (DEST / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    lines = ["# 법령 Knowledge 준비본 14종", "", "| 문서 | 시행일 | 본문 조문 수 | 파일 |", "|---|---|---:|---|"]
    for row in results:
        day = row["effective"]
        lines.append(f"| {row['name']} | {day[:4]}-{day[4:6]}-{day[6:]} | {row['article_count']} | [{row['file']}]({row['file']}) |")
    lines += ["", "| 항목 | 내용 |", "|---|---|",
              "| 파일 | UTF-8 TXT 14개. 공식 HTML에서 기계 추출한 사본이며 요약·재작성하지 않음 |",
              "| 출처 | 각 TXT 머리에 공식 URL·시행 정보·원본 파일명·SHA-256 표기 |",
              "| 수록 | 선택한 시행 버전의 본문·장 제목·페이지에 수록된 부칙. 별표·서식 첨부파일 자체는 제외 |",
              "| 이미지 | 본문·부칙의 표 이미지 내용은 추출하지 않음. 해당 위치에 공식 이미지 URL을 표시하고 manifest에 기록 |",
              "| 변환 | HTML 태그·버튼·스크립트·메뉴를 제외하고 블록 줄바꿈·공백만 정리 |",
              "| 대조 | 14개 원본 해시 일치. 이미지 URL 안내를 제외한 추출 텍스트는 선택 영역의 비공백 문자와 모두 일치. 항·호·목 순서 유지 |",
              "| 용도 | 법령 확인 참고 자료. 검색 결과로 소관을 판정하거나 도구 카드를 다시 쓰지 않음 |",
              "| 현재 상태 | 빌더 업로드·검색 연결·검색 품질 검증 전. TXT 파일 14개가 업로드 후보이며 이 README·manifest는 내부 기록 |", "",
              "[공식 HTML 원본 목록](../official/2026-12-06/README.md) · [추출 기록](manifest.json) · [ZIP](../법령_Knowledge준비14종_2026-12-06.zip)", "",
              "재생성: 저장소 루트에서 `python minwon-pingpong/docs/knowledge/tools/extract_laws.py`.",
              "원본 페이지 자체에 표시된 '생략'과 개정 주석은 그대로 둔다. 전체 법령의 법률 해석 검토나 별표 대조를 마쳤다는 뜻은 아니다.", ""]
    (DEST / "README.md").write_text("\n".join(lines), encoding="utf-8")
    with ZipFile(ARCHIVE, "w", ZIP_DEFLATED) as archive:
        for file in [*(DEST / row["file"] for row in results), DEST / "README.md", DEST / "manifest.json"]:
            archive.write(file, file.name)
    with ZipFile(ARCHIVE) as archive:
        assert len(archive.namelist()) == 16 and archive.testzip() is None
    print(json.dumps({"files": len(results), "matched": sum(row["nonwhitespace_match"] for row in results),
                      "zip_bytes": ARCHIVE.stat().st_size}, ensure_ascii=False))


if __name__ == "__main__":
    main()
