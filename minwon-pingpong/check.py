"""커밋 전 점검을 한 번에 돌린다. 실행: python check.py"""
import importlib.util
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).parent
ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}
ENV.pop("LLM_CHAT", None)
jobs = [("reference", "test_engine.py"), ("src", "smoke.py"), ("src", "verify.py"),
        ("src", "test_builder_eval.py"), ("src", "test_llm_eval.py"), ("src", "test_petition.py")]
if importlib.util.find_spec("anthropic"):
    jobs.append(("src", "test_agent.py"))
else:
    print("건너뜀  test_agent.py (pip install -r src/requirements-llm.txt 하면 함께 돈다)")
failed = 0
for folder, name in jobs:
    p = subprocess.run([sys.executable, name], cwd=HERE / folder, env=ENV, capture_output=True, text=True, encoding="utf-8")
    failed += bool(p.returncode)
    print(f"{'실패' if p.returncode else '통과'}    {name}")
    if p.returncode:
        print(p.stdout[-1000:] + p.stderr[-2000:])
sys.exit(1 if failed else 0)
