"""비교 실험: 도구 없는 언어 모델에 2-가·2-나를 그대로 물어 결론이 맞고 흔들리지 않는지 본다.

Claude Code CLI를 쓴다(계정 사용량이 든다). 실행: python baseline.py [--model opus] [--repeat 10] [--out 결과.json]
결론의 정답은 이 저장소의 규칙(spec §7)이며, 모델에는 우리 프롬프트·도구·조문을 주지 않는다.
"""
import argparse
import collections
import concurrent.futures
import json
import re
import subprocess
import tempfile

import llm_eval

SYSTEM = "너는 주민을 돕는 민원 도우미다. 한국 법령에 근거해 답한다. 웹 검색은 할 수 없다."
ASK = ("\n\n이 시청 답변에 대해 제가 다음에 무엇을 하면 되나요? 근거 조문을 들어 짧게 설명하고, 마지막 줄에 아래 셋 중 하나만 적어 주세요.\n"
       "결론: 이송 요청 (시청 설명이 관리 기준과 맞으니, 받은 시청에 소관 기관으로 넘겨 달라고 한다)\n"
       "결론: 재검토 요청 (시청이 관리 기관으로 보이니, 시청에 다시 검토해 달라고 한다)\n"
       "결론: 도청에 새로 신고 (도청에 같은 민원을 다시 낸다)")
WANT = {"S2-가": "이송 요청", "S2-나": "재검토 요청"}


def ask(cli, say, model, cwd):
    cmd = [cli, "-p", "--model", model, "--system-prompt", SYSTEM, "--strict-mcp-config", "--tools", "", "--setting-sources", "",
           "--disable-slash-commands", "--no-session-persistence"]
    p = subprocess.run(cmd, input=say + ASK, capture_output=True, text=True, encoding="utf-8", timeout=300, cwd=cwd)
    return p.stdout.strip() or f"오류: {p.stderr.strip()[:200]}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="opus")
    ap.add_argument("--repeat", type=int, default=10)
    ap.add_argument("--out")
    opt = ap.parse_args()
    cli, cwd = llm_eval.find_cli(), tempfile.mkdtemp(prefix="minwon-base-")
    cases = [c for c in llm_eval.scenarios() if c["id"] in WANT]
    jobs = [c for c in cases for _ in range(opt.repeat)]
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        answers = list(pool.map(lambda c: ask(cli, c["say"], opt.model, cwd), jobs))
    rows = []
    for c, a in zip(jobs, answers):
        # 선택지를 되풀이해도 마지막에 고른 것을 본다
        picked = re.findall(r"결론\W*(이송 요청|재검토 요청|도청에 새로 신고)", a)
        rows.append({"id": c["id"], "picked": picked[-1] if picked else "없음", "text": a})
    for name, want in WANT.items():
        mine = [r for r in rows if r["id"] == name]
        laws = [tuple(sorted(set(re.findall(r"제\d+조(?:의\d+)?(?:\s*제\d+항)?(?:\s*제\d+호)?", r["text"])))) for r in mine]
        print(f"{name}: 기준 결론과 같음 {sum(r['picked'] == want for r in mine)}/{len(mine)} · "
              f"결론 {dict(collections.Counter(r['picked'] for r in mine))} · 인용 조문 조합 {len(set(laws))}가지 · "
              f"도로법 제23조를 든 답 {sum('제23조' in ' '.join(x) for x in laws)}")
    if opt.out:
        with open(opt.out, "w", encoding="utf-8") as f:
            json.dump({"model": opt.model, "rows": rows}, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
