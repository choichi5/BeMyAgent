"""빌더 검사기의 가짜 응답 검사. 네트워크와 실제 키는 쓰지 않는다."""
import contextlib
import http.client
import io
import json
import os
import unittest
import urllib.error
from unittest.mock import patch

import builder_eval


def response(text):
    return json.dumps({"outputs": [{"outputs": [{"results": {"message": {"text": text}}}]}]}).encode()


class BuilderEvalTests(unittest.TestCase):
    def setUp(self):
        self.subject = builder_eval
        self.card = "## 신고할 곳\n**보낼 곳:** 한빛시장\n`재현키 a9a0e55a`"
        self.case = {"id": "S1", "key": "a9a0e55a", "display_markdown": self.card}

    def test_provider_response_path(self):
        self.assertEqual(self.subject.parse_response(response(self.card)), self.card)

    def test_additional_outputs_are_not_silently_ignored(self):
        for level in ("outer", "inner"):
            payload = json.loads(response(self.card))
            target = payload["outputs"] if level == "outer" else payload["outputs"][0]["outputs"]
            target.append({"results": {"message": {"text": "근거 없는 추가 설명"}}})
            with self.subTest(level=level), self.assertRaises(self.subject.EvalError):
                self.subject.parse_response(json.dumps(payload))

    def test_empty_invalid_or_wrong_shape_response_fails(self):
        for raw in (b"", b"not json", b"null", b"[]", b"{}", b'{"outputs":[]}',
                    response(""), response(None), response(["text"]), b'"busy"'):
            with self.subTest(raw=raw), self.assertRaises(self.subject.EvalError):
                self.subject.parse_response(raw)

    def test_same_key_does_not_hide_changed_card(self):
        got = self.subject.grade(self.case, self.card.replace("한빛시장", "경기도지사"))
        self.assertTrue(got["key_ok"])
        self.assertFalse(got["card_ok"])
        self.assertFalse(got["ok"])

    def test_card_and_key_must_both_match(self):
        self.assertTrue(self.subject.grade(self.case, self.card)["ok"])
        self.assertFalse(self.subject.grade(self.case, self.card.replace("a9a0e55a", "00000000"))["ok"])
        self.assertFalse(self.subject.grade(self.case, "a9a0e55a")["ok"])

    def test_additional_comment_and_missing_heading_fail(self):
        for changed in ("설명입니다.\n" + self.card, self.card + "\n해결됐습니다.", self.card[3:]):
            with self.subTest(changed=changed):
                self.assertFalse(self.subject.grade(self.case, changed)["ok"])

    def test_crlf_transport_does_not_change_card(self):
        self.assertTrue(self.subject.grade(self.case, self.card.replace("\n", "\r\n"))["ok"])

    def test_http_200_busy_message_fails(self):
        text = self.subject.parse_response(response("현재 요청이 많아 혼잡합니다. 잠시 후 다시 시도해 주세요."))
        self.assertFalse(self.subject.grade(self.case, text)["ok"])

    def test_local_expected_cards_use_unchanged_scenario_keys(self):
        cases = self.subject.cases()
        self.assertEqual([(c["id"], c["key"]) for c in cases], [
            ("S1", "a9a0e55a"), ("S2-가", "afcefa5f"), ("S2-나", "1260e7a7"), ("S3", "7575cbbd")])
        for case in cases:
            with self.subTest(case=case["id"]):
                self.assertIn(case["key"], case["display_markdown"])
                self.assertIn("복사할 글", case["display_markdown"])
        self.assertIn("## 이송 요청", cases[1]["display_markdown"])
        self.assertIn("## 재검토 요청", cases[2]["display_markdown"])
        self.assertIn("이송 1회", cases[3]["display_markdown"])

    def test_post_contract_and_timeout(self):
        observed = []

        def fake_open(opener, request, timeout):
            observed.append((request.full_url, request.get_method(), dict(request.header_items()),
                             json.loads(request.data), timeout))
            return io.BytesIO(response(self.card))

        with patch("urllib.request.OpenerDirector.open", fake_open):
            text = self.subject.request("https://builder.example/agent/v1/run", "test-secret", "가상 주민 입력", 12)
        self.assertEqual(text, self.card)
        self.assertEqual(observed, [("https://builder.example/agent/v1/run", "POST",
                                   {"Content-type": "application/json", "X-api-key": "test-secret"},
                                   {"input_value": "가상 주민 입력"}, 12)])

    def test_http_network_and_timeout_errors_are_redacted(self):
        errors = [urllib.error.HTTPError("https://secret.invalid", 429, "test-secret", {}, None),
                  urllib.error.URLError("test-secret"), TimeoutError("test-secret"),
                  http.client.IncompleteRead(b"test-secret"), http.client.InvalidURL("test-secret")]
        for error in errors:
            with self.subTest(kind=type(error).__name__), patch("urllib.request.OpenerDirector.open", side_effect=error):
                with self.assertRaises(self.subject.EvalError) as caught:
                    self.subject.request("https://builder.example/agent/v1/run", "test-secret", "입력", 12)
                self.assertNotIn("test-secret", str(caught.exception))
                self.assertNotIn("secret.invalid", str(caught.exception))

    def test_oversized_response_fails(self):
        with patch("urllib.request.OpenerDirector.open", return_value=io.BytesIO(b"x" * (1024 * 1024 + 1))):
            with self.assertRaises(self.subject.EvalError):
                self.subject.request("https://builder.example/agent/v1/run", "test-secret", "입력", 12)

    def test_redirect_is_not_followed_with_key(self):
        handler = self.subject.NoRedirect()
        self.assertIsNone(handler.redirect_request(None, None, 302, "redirect", {}, "https://other.example"))

    def run_main(self, args, env=None, body=None):
        output = io.StringIO()
        seen = []

        def fake_open(opener, request, timeout):
            seen.append(json.loads(request.data))
            return io.BytesIO(body if body is not None else b"{}")

        with patch.dict(os.environ, env or {}, clear=True), contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(output), patch("urllib.request.OpenerDirector.open", fake_open):
            code = self.subject.main(args)
        return code, output.getvalue(), seen

    def test_no_arguments_and_list_never_call_network(self):
        code, _, seen = self.run_main([])
        self.assertEqual(code, 2)
        self.assertEqual(seen, [])
        code, text, seen = self.run_main(["--list"])
        self.assertEqual(code, 0)
        self.assertIn("S2-나", text)
        self.assertEqual(seen, [])

    def test_missing_credentials_and_unsafe_endpoints_do_not_call_network(self):
        for endpoint, key in (("", ""), ("https://builder.example/agent/v1/run", ""),
                              ("http://builder.example/agent/v1/run", "test-secret"),
                              ("https://user:test-secret@builder.example/agent/v1/run", "test-secret"),
                              ("https://builder.example/agent/v1/run?key=test-secret", "test-secret"),
                              ("https://builder.example/wrong", "test-secret")):
            with self.subTest(endpoint=endpoint):
                code, text, seen = self.run_main(["--case", "S1"], {"BUILDER_ENDPOINT": endpoint, "BUILDER_API_KEY": key})
                self.assertEqual(code, 2)
                self.assertNotIn("test-secret", text)
                self.assertEqual(seen, [])

    def test_repeat_defaults_to_one_and_never_prints_response_or_key(self):
        secret = "not-a-real-builder-key"
        code, text, seen = self.run_main(["--case", "S1"],
                                        {"BUILDER_ENDPOINT": "https://builder.example/agent/v1/run", "BUILDER_API_KEY": secret},
                                        response(secret))
        self.assertEqual(code, 1)
        self.assertEqual(len(seen), 1)
        self.assertNotIn(secret, text)

    def test_single_case_success_has_success_exit_code(self):
        card = self.subject.cases()[0]["display_markdown"]
        code, text, seen = self.run_main(["--case", "S1"],
                                        {"BUILDER_ENDPOINT": "https://builder.example/agent/v1/run", "BUILDER_API_KEY": "test-key"},
                                        response(card))
        self.assertEqual(code, 0)
        self.assertEqual(len(seen), 1)
        self.assertIn("통과", text)

    def test_multiple_sessions_require_explicit_interval_over_six_minutes(self):
        for args in (["--case", "all"], ["--case", "S1", "--repeat", "2"],
                     ["--case", "S1", "--repeat", "2", "--interval", "360"],
                     ["--case", "S1", "--repeat", "0"], ["--case", "S1", "--timeout", "301"]):
            with self.subTest(args=args):
                code, _, seen = self.run_main(args)
                self.assertEqual(code, 2)
                self.assertEqual(seen, [])

    def test_repeat_waits_between_new_sessions_without_reusing_id(self):
        waits = []
        card = self.subject.cases()[0]["display_markdown"]
        with patch("time.sleep", waits.append):
            code, _, seen = self.run_main(["--case", "S1", "--repeat", "2", "--interval", "361"],
                                         {"BUILDER_ENDPOINT": "https://builder.example/agent/v1/run", "BUILDER_API_KEY": "test-key"},
                                         response(card))
        self.assertEqual(code, 0)
        self.assertEqual(waits, [361])
        self.assertEqual(len(seen), 2)
        self.assertTrue(all(set(payload) == {"input_value"} for payload in seen))


if __name__ == "__main__":
    unittest.main()
