"""Document-specific evidence for rare gaps, with independent contrasts."""

import unittest

from shift_space import Checker


class EvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = Checker()

    def test_noun_forms_and_location_in_mixed_prose(self):
        forms = "풍차 풍차 풍차 풍차가 풍차를 풍차의"
        for pair in ["풍 차들을", "풍차 들을", "풍 차로부터", "풍 차에서만"]:
            with self.subTest(pair=pair):
                text = f"API로 {pair} 확인했다."
                vocabulary = self.checker.document_vocabulary([forms, text])
                self.assertEqual(self.checker.find(text), [])
                (hit,) = self.checker.find(text, vocabulary=vocabulary)
                self.assertEqual(
                    (hit["offset"], hit["before"], hit["after"]), (6, pair, pair.replace(" ", ""))
                )
                self.assertFalse(
                    self.checker.find(text.replace(pair, hit["after"]), vocabulary=vocabulary)
                )

    def test_across_paragraphs(self):
        vocab = self.checker.document_vocabulary(["빗방울 빗방울 빗방울 빗방울이 빗방울을 빗방울에"])
        (hit,) = self.checker.find_boundary("창문에 맺힌 빗", "방울들이 빛난다.", vocabulary=vocab)
        self.assertEqual((hit["before"], hit["after"]), ("빗¶방울들이", "빗방울들이"))

    def test_repetition_and_incompatible_case(self):
        for text, forms in [
            ("풍 차들에게", "풍차 풍차가 풍차를"),
            ("풍 차으로부터", "풍차 풍차가 풍차를 풍차의"),
            ("벽 돌으로부터", "벽돌 벽돌이 벽돌을 벽돌에"),
            ("자료 과학에서", "자료과학 자료과학이 자료과학을 자료과학에 과학의 과학을"),
            ("딥 러닝을", "딥러닝 딥러닝을 딥러닝에 딥러닝의"),
            ("평균 제곱오차를", "평균제곱오차 평균제곱오차의 평균제곱오차가 평균제곱오차를"),
        ]:
            with self.subTest(text=text):
                vocab = self.checker.document_vocabulary([text, *[forms] * 10])
                self.assertFalse(self.checker.find(text, vocabulary=vocab))

    def test_hearing_and_plural(self):
        for stem, right in [
            ("처음", "들은 노래다."),
            ("보고", "들은 것을 쓴다."),
            ("잘못", "들은 이야기다."),
            ("소리", "들을 준비가 됐다."),
            ("모두", "들을 수 있다."),
            ("거짓말", "들을 기회가 없다."),
            ("이야기", "들은 대로 적었다."),
        ]:
            with self.subTest(stem=stem):
                forms = [stem + suffix for suffix in ("", "", "", "에", "도", "의", "만")]
                vocab = self.checker.document_vocabulary(forms)
                self.assertFalse(self.checker.find(stem + " " + right, vocabulary=vocab))
                self.assertFalse(self.checker.find_boundary(stem, right, vocabulary=vocab))

    def test_plural_followed_by_an_adverb(self):
        vocab = self.checker.document_vocabulary(["부호 부호 부호 부호를 부호의 부호가"])
        (hit,) = self.checker.find("부호 들은 다음에 설명한다.", vocabulary=vocab)
        self.assertEqual(hit["after"], "부호들은")

    def test_no_longer_vs_unusual(self):
        vocab = self.checker.document_vocabulary(["이상하고 이상하다 이상하게"])
        self.assertFalse(self.checker.find("연습을 더 이상 하지 않는다.", vocabulary=vocab))
        (hit,) = self.checker.find("결과가 이상 하지 않다.", vocabulary=vocab)
        self.assertEqual(hit["after"], "이상하지")

    def test_matching_derivation(self):
        forms = ["평가하고 평가하는"]
        vocab = self.checker.document_vocabulary(forms)
        (hit,) = self.checker.find("평가 하면", vocabulary=vocab)
        self.assertEqual(hit["after"], "평가하면")
        for text in ("평가 된다면", "평가 해제된다"):
            self.assertFalse(self.checker.find(text, vocabulary=vocab))
