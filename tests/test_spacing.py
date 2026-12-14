"""Contrast ambiguous spaces with broken words and broken sentences."""

import unittest

from shift_space import Checker


class SpacingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = Checker()

    def test_marked_span(self):
        for text, before, after in (
            ("파일을 만들 지 말지 고민이다.", "만들 지", "만들지"),
            ("출발을 할 지 모른다.", "할 지", "할지"),
            ("이사한지 오래다.", "사한지", "사한 지"),
            ("내용을 기록하는데 도움을 주었다.", "는데", "는 데"),
            ("지금은 두 개 밖에 없다.", "두 개 밖에", "두 개밖에"),
            ("그 대로 두었다.", "그 대로", "그대로"),
            ("이 뿐만 아니라", "이 뿐", "이뿐"),
            ("시간이 지나면 밝혀 진다.", "밝혀 진다", "밝혀진다"),
            ("더 어려워지 는 과정", "어려워지 는", "어려워지는"),
            ("내일 알 게 된다.", "알 게", "알게"),
            ("왜 그렇 지?", "그렇 지", "그렇지"),
            ("함께 알 고 있다.", "알 고", "알고"),
            ("제품이 만 들어진다.", "만 들어진다", "만들어진다"),
            ("오늘 날 짜와 시간", "날 짜와", "날짜와"),
            ("전체 로 직을 확인했다.", "로 직을", "로직을"),
            ("사용자 의 견이 궁금하다.", "의 견이", "의견이"),
            ("API가 바뀌었다.다시 확인하자.", ".", ". "),
            ("무엇일까요?다음에 만나요.", "?", "? "),
            ("책상,의자와 연필", ",", ", "),
        ):
            with self.subTest(text=text):
                hits = self.checker.find(text)
                self.assertEqual(
                    [(h["offset"], h["before"], h["after"]) for h in hits],
                    [(text.index(before) + 1, before, after)],
                )
                self.assertFalse(self.checker.find(text.replace(before, after)))

    def test_independent_phrases(self):
        for text in (
            "그 대로를 따라 걷는다.",
            "내가 알 게 뭐야?",
            "더 알 게 없다.",
            "그 대로 옆 건물이다.",
            "그 대로 건너편에 있다.",
            "그 일을 하는 데 시간이 든다.",
            "집 밖에 있다.",
            "표에는 네 줄뿐이다.",
            "왜?라고 물었다.",
            "아직 남아 있는 자료를 전부 다 읽었다.",
            "문장을 기록하는데 전화가 왔다.",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.checker.find(text))

    def test_document_evidence_cannot_override_ambiguous_phrases(self):
        for phrase in ("오픈 소스", "머신 러닝", "자료 구조", "남아 있는", "전부 다", "하는 데"):
            with self.subTest(phrase=phrase):
                vocab = self.checker.document_vocabulary([phrase] + [phrase.replace(" ", "")] * 20)
                self.assertFalse(self.checker.find(phrase, vocabulary=vocab))

    def test_structural_interruption(self):
        for left, right, rule, replacement in (
            (
                "We decided to take another look at the",
                "results of the previous experiment.",
                "en.continuation",
                "the results",
            ),
            (
                "여러 파일에 같은 방법을 사용할",
                "수 있다. 먼저 목록을 확인한다.",
                "ko.continuation",
                "사용할 수",
            ),
            (
                "다른 사람도 내용을 확인할 수",
                "있는 방법을 찾아서 기록했다.",
                "ko.continuation",
                "수 있는",
            ),
            ("새로 적용할 로직", "의 설명이다.", "ko.boundary", "로직의"),
        ):
            with self.subTest(left=left):
                (hit,) = self.checker.find_boundary(left, right)
                self.assertEqual((hit["rule"], hit["after"]), (rule, replacement))
                self.assertFalse(self.checker.find_boundary(left, right, interrupted=True))
        for left, right, after in (
            ("큰 메", "모리를 사용한다.", "메모리를"),
            ("이유 때문", "에 그렇다.", "때문에"),
            ("위에 있", "는 글이다.", "있는"),
        ):
            with self.subTest(left=left):
                (hit,) = self.checker.find_boundary(left, right, interrupted=True)
                self.assertEqual(hit["after"], after)
        self.assertFalse(
            self.checker.find_boundary(
                "We decided to take another look at the", "in the previous experiment."
            )
        )
        self.assertFalse(self.checker.find_boundary("할 수", "있다"))
        self.assertFalse(self.checker.find_boundary("The end.", "another line starts here."))


if __name__ == "__main__":
    unittest.main()
