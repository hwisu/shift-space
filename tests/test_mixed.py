import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import patch

from shift_space import Checker, check
from shift_space.cli import main


class MixedTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = Checker()

    def test_spans_and_stable_fixes(self):
        for before, expected in (
            ("Python를 배우고 API 을 호출한다.", "Python을 배우고 API를 호출한다."),
            ("URL으로 열고 JSON로 받자.", "URL로 열고 JSON으로 받자."),
            ("PDF 은 쉽고 HTML는 어렵다.", "PDF는 쉽고 HTML은 어렵다."),
            ("SQL으로 검색하고 CPU을 사용한다.", "SQL로 검색하고 CPU를 사용한다."),
            ("OpenAI 의 API 가 바뀌었다.", "OpenAI의 API가 바뀌었다."),
            ("Node.js 을 설치했다.", "Node.js를 설치했다."),
            ("GitHub 에서 코드를 읽었다.", "GitHub에서 코드를 읽었다."),
            ("🙂 API 를호출했다. Python로작성했습니다.", "🙂 API를 호출했다. Python으로 작성했습니다."),
            (
                "speling을 확인하고 enviroment 를 수정한다.",
                "spelling을 확인하고 environment를 수정한다.",
            ),
            (
                "공책를 읽고 API을 호출했다. Check teh speling.",
                "공책을 읽고 API를 호출했다. Check the spelling.",
            ),
        ):
            with self.subTest(before=before):
                limit = len(before)
                text = before
                for hit in reversed(self.checker.find(text)):
                    start = hit["offset"] - 1
                    stop = start + len(hit["before"])
                    self.assertLessEqual(stop, limit)
                    self.assertEqual(text[start:stop], hit["before"])
                    text = text[:start] + hit["after"] + text[stop:]
                    limit = start
                self.assertEqual(text, expected)
                self.assertEqual(self.checker.find(text), [])

    def test_ambiguous_or_protected(self):
        for sample in (
            "API가이드 API에서만 PDF를 확인했다.",
            "API 이 문서는 예시다.",
            "my_API을 v2API을 my-API을",
            "help@API은 https://example.org/Python를",
            "\x60API을\x60 또는 \x60speling을\x60",
            "‘Python를’은 잘못 쓴 예시다.",
            "라벨 XYZ은 보존한다.",
            "API\n을",
        ):
            with self.subTest(text=sample):
                self.assertEqual(self.checker.find(sample), [])

    def test_personal_reading_is_local(self):
        self.assertEqual(check("ABC를", readings={"ABC": "에이비엠"})[0]["after"], "ABC을")
        self.assertEqual(self.checker.find("ABC를"), [])
        self.assertEqual(Checker(ignore=["API"]).find("API을"), [])
        for k, v in ((".*", "엠"), ("OK", ""), ("ABC", "ABC")):
            with self.assertRaises(ValueError):
                Checker(readings={k: v})

    def test_language_selection(self):
        for lang in ("en", "ko"):
            self.assertEqual(Checker(lang).find("API을 쓴다."), [])


class CliTests(unittest.TestCase):
    def test_stdin_json_and_nonzero(self):
        data = "첫 줄\n🙂 API을 호출한다.\nlearn-\ning starts."
        out = io.StringIO()
        with patch("sys.stdin", io.StringIO(data)), redirect_stdout(out):
            self.assertEqual(main(["--json", "--fail-on-findings"]), 1)
        rows = json.loads(out.getvalue())
        self.assertEqual(
            [(r["line"], r["offset"], r["after"]) for r in rows], [(2, 3, "API를"), (3, 1, "learning")]
        )

    def test_clean(self):
        with patch("sys.stdin", io.StringIO("Python을 배웠다.")), redirect_stdout(io.StringIO()):
            self.assertEqual(main(["--fail-on-findings"]), 0)

    def test_usage_error(self):
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as cm:
            main(["--reading", "invalid"])
        self.assertEqual(cm.exception.code, 2)
