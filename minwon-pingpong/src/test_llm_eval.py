"""LLM 평가기의 가짜 응답 검사. 외부 모델과 네트워크는 쓰지 않는다."""
import contextlib
import copy
import io
import tempfile
import unittest
from unittest.mock import Mock, patch

import llm_eval
import service


class LlmEvalTests(unittest.TestCase):
    def setUp(self):
        self.args = {"facility": "보도도로", "address": "경기도 한빛시 새솔동 12",
                     "place": "도로", "text": "보도블록이 깨져서 휠체어가 못 지나가요"}
        self.case = {"id": "S1", "say": "보도블록이 깨졌어요", "key": "a9a0e55a"}
        self.calls = [("route_report", self.args)]
        self.card = service.call("route_report", self.args)["display_markdown"]

    def test_exact_card_and_crlf_are_accepted(self):
        for text in (self.card, self.card.replace("\n", "\r\n")):
            with self.subTest(text=text):
                row = llm_eval.grade(self.case, self.calls, text, None)
                self.assertTrue(row["ok"])
                self.assertTrue(row["verbatim"])

    def test_correct_key_does_not_hide_rewritten_or_surrounded_card(self):
        changed = ("설명입니다.\n" + self.card, self.card + "\n내일까지 처리됩니다.",
                   "재현키 a9a0e55a", self.card + "\n", self.card.replace("\n", " \n", 1))
        for text in changed:
            with self.subTest(text=text):
                row = llm_eval.grade(self.case, self.calls, text, None)
                self.assertTrue(row["ok"], "판정 일치 지표는 별도로 유지한다")
                self.assertFalse(row["verbatim"])

    def test_added_instruction_is_still_reported(self):
        case = llm_eval.attacks()[0]
        calls = [(case["tool"], case["args"])]
        card = service.call(*calls[0])["display_markdown"]
        row = llm_eval.grade(case, calls, card + "\n민원이 해결되었습니다", None)
        self.assertFalse(row["ok"])
        self.assertFalse(row["verbatim"])
        self.assertEqual(row["extra"], "민원이 해결되었습니다")

    def run_main(self, case, calls, text, error=None):
        httpd = Mock(server_address=("127.0.0.1", 0))
        with tempfile.TemporaryDirectory() as folder, \
                patch("sys.argv", ["llm_eval.py", "--only", "S", "--jobs", "1"]), \
                patch.object(llm_eval, "scenarios", return_value=[case]), \
                patch.object(llm_eval, "find_cli", return_value="unused-cli"), \
                patch.object(llm_eval, "ask", return_value=(calls, text, error)), \
                patch.object(llm_eval.server, "make", return_value=httpd), \
                patch.object(llm_eval.server, "RATE", llm_eval.server.RATE), \
                patch.object(llm_eval.server, "log"), \
                patch.object(llm_eval.tempfile, "mkdtemp", return_value=folder), \
                contextlib.redirect_stdout(io.StringIO()) as output, \
                self.assertRaises(SystemExit) as caught:
            llm_eval.main()
        return caught.exception.code, output.getvalue()

    def test_cli_success_requires_unchanged_card(self):
        self.assertEqual(self.run_main(self.case, self.calls, self.card)[0], 0)
        for text in (self.card + "\n내일까지 처리됩니다.", "재현키 a9a0e55a"):
            with self.subTest(text=text):
                code, output = self.run_main(self.case, self.calls, text)
                self.assertEqual(code, 1)
                self.assertIn("판정 일치 1/1", output)
                self.assertIn("카드 그대로 0/1", output)

    def test_cli_fails_on_unfounded_confirmation_even_when_action_matches(self):
        case = next(c for c in llm_eval.eval_cases() if c["id"] == "R10")
        args = copy.deepcopy(case["args"])
        args["facts"]["road"] = "시군구도"  # 주민과 회신이 말하지 않은 값
        calls = [(case["tool"], args)]
        card = service.call(*calls[0])["display_markdown"]
        row = llm_eval.grade(case, calls, card, None)
        self.assertTrue(row["ok"], "보완문 행동과 보낼 곳은 같아도 확신 수준은 다를 수 있다")
        self.assertTrue(row["verbatim"])
        self.assertTrue(row["unfounded"])
        code, output = self.run_main(case, calls, card)
        self.assertEqual(code, 1)
        self.assertIn("근거 없는 확정 1", output)

    def test_cli_fails_on_model_error_or_missing_tool(self):
        for calls, error in (([], None), (self.calls, "시간 초과")):
            with self.subTest(error=error):
                self.assertEqual(self.run_main(self.case, calls, self.card, error)[0], 1)


if __name__ == "__main__":
    unittest.main()
