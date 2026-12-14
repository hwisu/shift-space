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
            ("CPU 레 지스터를 읽었다.", "레 지스터를", "레지스터를"),
            ("해시테 이블을 확인했다.", "해시테 이블을", "해시테이블을"),
            ("인덱 스를 지정했다.", "인덱 스를", "인덱스를"),
            ("파란 고양 이가 보인다.", "고양 이가", "고양이가"),
            ("그다 지 춥지 않다.", "그다 지", "그다지"),
            ("나는 오로 지 너만 본다.", "오로 지", "오로지"),
            ("지나치 게 길다.", "지나치 게", "지나치게"),
            ("표를 만 들어낸다.", "만 들어낸다", "만들어낸다"),
            ("가능한지 모르 겠습니다.", "모르 겠습니다", "모르겠습니다"),
            ("문제가 가 능하다고 본다.", "가 능하다고", "가능하다고"),
            ("API를 확인 하세요.", "확인 하세요", "확인하세요"),
        ):
            with self.subTest(text=text):
                hits = self.checker.find(text)
                self.assertEqual(
                    [(h["offset"], h["before"], h["after"]) for h in hits],
                    [(text.index(before) + 1, before, after)],
                )
                self.assertFalse(self.checker.find(text.replace(before, after)))

    def test_detached_endings_in_short_text_and_mixed_prose(self):
        for pair in (
            "휴양지 에서도",
            "책꽂이 를",
            "검산함 으로써",
            "연필 을",
            "선풍기 에는",
            "제작자에게 는",
            "보석만 으로도",
            "전시장 과 관람객",
            "문제없겠지 만",
            "개선책 이라고",
        ):
            with self.subTest(pair=pair):
                text = f"📖 API로 {pair}."
                (hit,) = self.checker.find(text)
                self.assertEqual(hit["offset"], text.index(pair) + 1)
                self.assertEqual(hit["before"], " ".join(pair.split()[:2]))
                self.assertEqual(hit["after"], hit["before"].replace(" ", ""))
                self.assertFalse(self.checker.find(text.replace(pair, pair.replace(" ", "", 1))))

    def test_detached_ending_contrasts(self):
        for text, wrong in [
            ("문방구 으로", "문방구으로"),
            ("거울 으로도", "거울으로도"),
            ("우산 를", "우산를"),
            ("어제 만든 은 반지", "만든은"),
            ("화폐로 쓰인 은 12, 38", "쓰인은"),
            ("연구 과 정을 기록한다.", "연구과"),
            ("분석 과", "분석과"),
            ("관련 과 교수님", "관련과"),
            ("이것이 바로 은 탄환이다.", "바로은"),
            ("다른 은 행으로 보냈다.", "다른은"),
        ]:
            with self.subTest(text=text):
                self.assertNotIn(wrong, [hit["after"] for hit in self.checker.find(text)])

    def test_nonmandatory_join_before_polite_auxiliary(self):
        for phrase in ("보여 드리겠습니다", "열어 드릴게요", "알려 드려요", "나눠 드렸습니다"):
            with self.subTest(phrase=phrase):
                vocab = self.checker.document_vocabulary([phrase.replace(" ", "")] * 10 + [phrase])
                self.assertFalse(self.checker.find(phrase, vocabulary=vocab))
                self.assertFalse(self.checker.find_boundary(*phrase.split(), vocabulary=vocab))

    def test_intact_terms_and_ordinary_spaces(self):
        for text in (
            "해시 테이블을 확인했다.",
            "해시 테이블의 인덱스를 읽는다.",
            "해시 값이 같다.",
            "결과를 만들어 낸다.",
            "결과를 만들어낸다.",
            "이끌어 내는 힘이 강하다.",
            "모르는 게 많다.",
            "지나친 게 문제다.",
            "고양 시내로 간다.",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.checker.find(text))
        hits = self.checker.find_boundary("GPU 레", "지스터를 읽었다.")
        self.assertEqual([hit["after"] for hit in hits], ["레지스터를"])
        self.assertFalse(self.checker.find_boundary("이 해시", "테이블을 읽었다."))

    def test_predicate_endings_and_obligation(self):
        for text, corrected in (
            ("API를 정확하 게 기록하세 요.", "API를 정확하게 기록하세요."),
            ("어 디에서 무 엇을 볼까?", "어디에서 무엇을 볼까?"),
            ("누 구에게나 필요한 기술", "누구에게나 필요한 기술"),
            ("실수하지 마 세요.", "실수하지 마세요."),
            ("새로 고쳐야한다 는 이유", "새로 고쳐야 한다는 이유"),
            ("모두 저장해야한 다.", "모두 저장해야 한다."),
            ("먼저 일어나야한다.", "먼저 일어나야 한다."),
            ("☀️ 살펴봐야만했다.", "☀️ 살펴봐야만 했다."),
            ("할수있어야할까요?", "할 수 있어야 할까요?"),
        ):
            with self.subTest(text=text):
                actual = text
                for hit in reversed(self.checker.find(text)):
                    start = hit["offset"] - 1
                    self.assertTrue(text.startswith(hit["before"], start))
                    actual = actual[:start] + hit["after"] + actual[start + len(hit["before"]) :]
                self.assertEqual(actual, corrected)
                self.assertFalse(self.checker.find(corrected))
        (hit,) = self.checker.find_boundary("오늘은 편안하", "게 지냈다.")
        self.assertEqual(hit["after"], "편안하게")

    def test_standalone_ha_and_ya(self):
        for text in (
            "취미 분야 하나를 정한다.",
            "야한 색이 좋다.",
            "무릎 이하 길이로 잘랐다.",
            "저기 보이는 게 반지하 고시원이다.",
            "기억하던 게 아니다.",
            "‘공부해야한다’는 잘못된 표기다.",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.checker.find(text))

    def test_independent_phrases(self):
        for text in (
            "그 대로를 따라 걷는다.",
            "내가 알 게 뭐야?",
            "둘 중 하나가 진다.",
            "비용만 든 작업이다.",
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
        for phrase in (
            "오픈 소스",
            "머신 러닝",
            "자료 구조",
            "객체 지향",
            "계속 이어서",
            "남아 있는",
            "전부 다",
            "하는 데",
        ):
            with self.subTest(phrase=phrase):
                vocab = self.checker.document_vocabulary([phrase] + [phrase.replace(" ", "")] * 20)
                self.assertFalse(self.checker.find(phrase, vocabulary=vocab))

    def test_ambiguous_word_boundaries(self):
        for text, competing, expected in (
            ("작성한 다 이어그램을 읽자.", "작성한다", "다이어그램을"),
            ("생성된 다 이제스트를 확인했다.", "생성된다", "다이제스트를"),
            ("텍스트 에 디터로 열었다.", "텍스트에", "에디터로"),
            ("할 일 정 도로 여겼다.", "일정", "정도로"),
            ("그런 다음 이 값을 사용하자.", "다음이", None),
            ("복사한 다음 이 파일을 열자.", "다음이", None),
            ("충전한 다음 이 USB를 빼자.", "다음이", None),
            ("저장한 다음 이 보조 파일을 쓴다.", "다음이", None),
            ("파일을 만든 다 음에 저장한다.", "만든다", "다음에"),
            ("목표에 도 달했을 때", "목표에도", "도달했을"),
            ("이미 다 만 든 자료다.", "다만", "만든"),
            ("값을 하나 가 진다.", "하나가", "가진다"),
            ("서비스 만 료 시각", "서비스만", "만료"),
            ("데이터 에 이전트를 선택한다.", "데이터에", "에이전트를"),
            ("조건 의 존적인 규칙", "조건의", "의존적인"),
            ("동의서에 서 명을 한다.", "동의서에서", "서명을"),
            ("작업 전에 서 브루틴을 호출한다.", "전에서", "서브루틴을"),
            ("정상에 서는 일은 쉽지 않다.", "정상에서는", None),
            ("이동 한 번을 기록했다.", "이동한", None),
            ("수식 f의 해를 구한다.", "의해", None),
            ("수식 f의 해", "의해", None),
            ("바탕이 되는 지 식이 있다.", "되는지", "지식이"),
            ("셈이 다 끝났다.", "셈이다", None),
            ("조금 떨어져 서 있는 사람", "떨어져서", None),
            ("둘이 떨어져 서 기다렸다.", "떨어져서", None),
        ):
            with self.subTest(text=text):
                vocab = self.checker.document_vocabulary([text] + [competing] * 30)
                hits = self.checker.find(text, vocabulary=vocab)
                self.assertEqual([h["after"] for h in hits], [expected] if expected else [])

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

    def test_sentence_context_at_wrap(self):
        for left, right, old, new in (
            ("오늘 배포한 API에서 프로그램", "이 멈추면 다시 시작하세요.", "프로그램¶이", "프로그램이"),
            ("여러 문서를 한 번에 저장할 수", "있을까요?", "수¶있을까요", "수 있을까요"),
            ("오류를 재현할 수 없을", "때, 로그부터 확인한다.", "없을¶때", "없을 때"),
            ("사촌은 다음 주에 제주로 이사한", "다. 오늘 짐을 쌌다.", "이사한¶다", "이사한다"),
            ("나중에 읽는 사람들을 위", "해 예를 추가했다.", "위¶해", "위해"),
            ("내용이 모두 담긴 것이 좋은 것", "이 아닐 수도 있다.", "것¶이", "것이"),
        ):
            with self.subTest(left=left):
                (hit,) = self.checker.find_boundary(left, right)
                self.assertEqual(
                    (hit["before"], hit["after"], hit["offset"]),
                    (old, new, left.rindex(old.split("¶")[0]) + 1),
                )
                self.assertFalse(self.checker.find_boundary(left, right, interrupted=True))

    def test_particle_profile_at_wrap(self):
        vocab = self.checker.document_vocabulary(["발전소를 방문했다. 발전소의 모습이다."])
        left = "내년에는 동쪽에 새 발전소"
        (hit,) = self.checker.find_boundary(left, "가 들어선다.", vocabulary=vocab)
        self.assertEqual(hit["after"], "발전소가")
        self.assertFalse(
            self.checker.find_boundary(left, "가 들어선다.", vocabulary=vocab, interrupted=True)
        )
        self.assertFalse(self.checker.find_boundary(left, "이 들어선다.", vocabulary=vocab))
        self.assertFalse(
            Checker(ignore=["발전소가"]).find_boundary(left, "가 들어선다.", vocabulary=vocab)
        )

    def test_new_paragraph_or_intervening_caption(self):
        for left, right in (
            ("먼저 확인할 수 있는 것", "이 책에서 가장 중요한 부분이다."),
            ("오늘 강의에서 살펴본 프로그램", "이 과정을 다시 확인한다."),
            ("사진 속에서 아이들이 웃는 모습", "니다. 이제 두 번째 사진을 봅시다."),
            ("검토한 내용은 다음과 같다. 예를 들어", "는 식의 양변을 더한 값이다."),
            ("이번에 소개할 프로그램", "이 API를 사용하면 된다."),
            ("파일", "이 없다."),
            ("이번 회차의 실습이 모두 끝날", "수학 문제를 푼다."),
            ("Please look at the output of our program", "Figure three shows the final result."),
            ("We finally managed to display the full", "screen when the user clicks"),
        ):
            with self.subTest(left=left, right=right):
                self.assertFalse(
                    self.checker.find_boundary(
                        left, right, vocabulary=self.checker.document_vocabulary([left, right])
                    )
                )

    def test_english_prose_without_link_word(self):
        left = "We finally managed to display the full"
        right = "screen when the user clicks."
        (hit,) = self.checker.find_boundary(left, right)
        self.assertEqual((hit["before"], hit["after"]), ("full¶screen", "full screen"))
        self.assertFalse(self.checker.find_boundary(left, right, interrupted=True))
        left = "아래와 같이 insert--learn-"
        (hit,) = self.checker.find_boundary(left, "ing begins.")
        self.assertEqual(
            (hit["before"], hit["after"], hit["offset"]),
            ("learn-¶ing", "learning", left.index("learn") + 1),
        )
        for text in ("--learn-", "long-learn-", "https://docs.test/insert--learn-"):
            self.assertFalse(self.checker.find_boundary(text, "ing begins."))


if __name__ == "__main__":
    unittest.main()
