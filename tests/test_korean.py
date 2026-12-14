"""Regression and contrast tests for the optional prose checker."""

import unittest

from shift_space.korean import KoreanChecker


class ProseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = KoreanChecker()

    def contrast(self, old, new):
        hits = self.check.find(old)
        self.assertTrue(hits, old)
        limit = len(old)
        for hit in reversed(hits):
            start = hit["offset"] - 1
            end = start + len(hit["before"])
            self.assertLessEqual(end, limit)
            self.assertEqual(old[start:end], hit["before"])
            old = old[:start] + hit["after"] + old[end:]
            limit = start
        self.assertEqual(old, new)
        self.assertEqual(self.check.find(new), [])

    def test_negative_auxiliary_or_adverb(self):
        for left, right in (
            ("응답하지 않", "으면"),
            ("의도치 않", "았다"),
            ("늦진 않", "겠지"),
            ("읽지도 않", "았습니다"),
            ("연결하지는 않", "아도"),
        ):
            with self.subTest(left=left, right=right):
                self.contrast(left + " " + right + ".", left + right + ".")
                hits = self.check.find_boundary(left, right + ".")
                self.assertEqual(
                    [(h["before"], h["after"]) for h in hits], [("않¶" + right, "않" + right)]
                )
        self.contrast("그 사진 않 보여요.", "그 사진 안 보여요.")
        self.contrast("왜 않 되죠?", "왜 안 되죠?")
        self.contrast("그렇게 하면 않돼.", "그렇게 하면 안 돼.")
        for text in ("포기하지 않되 무리하지 마라.", "쉽진 않되 할 수 있다.", "듣지는 않되 기록한다."):
            self.assertEqual(self.check.find(text), [], text)

    def test_split_plural_precedes_partial_spelling_rule(self):
        self.contrast("이 조 건들이 필요하다.", "이 조건들이 필요하다.")
        self.contrast("에이전 시들은 달랐다.", "에이전시들은 달랐다.")
        self.assertEqual(self.check.find("A조 건들을 검토했다."), [])

    def test_move_gap_before_de_only_for_nominal_use(self):
        self.contrast("파일을 찾 는데 도움이 된다.", "파일을 찾는 데 도움이 된다.")
        self.contrast("책을 읽 는데 두 시간 걸렸다.", "책을 읽는 데 두 시간 걸렸다.")
        self.contrast("파일을 찾 는데 보이지 않았다.", "파일을 찾는데 보이지 않았다.")
        hits = self.check.find_boundary("문서를 읽", "는데 세 시간 걸린다.")
        self.assertEqual([h["after"] for h in hits], ["읽는 데"])

    def test_detached_tense_and_connective_endings(self):
        for left, tail in (
            ("요청을 받", "았습니다"),
            ("API가 바뀌", "었다면"),
            ("일이 많", "으면"),
            ("코드를 읽", "으려면"),
            ("파일이 없", "으니까요"),
            ("시간이 있었", "으며"),
            ("기록을 찾", "아야만"),
            ("도움을 주", "셨는데요"),
            ("먼저 보", "겠다는"),
            ("값이 같", "으며"),
            ("기능이 필요하", "다면"),
            ("모두 들", "었습니다"),
            ("말을 들", "었으니까요"),
            ("네트워크의 끝", "으로"),
            ("시간이 걸리지 않", "았기에"),
        ):
            with self.subTest(left=left, tail=tail):
                self.contrast(left + " " + tail + ".", left + tail + ".")
        for s in (
            "한 주 동안",
            "조금씩 바뀌는 것",
            "좋 었다면",
            "읽 았던",
            "보 으면",
            "들 으면",
            "다음 주 의사 일정",
            "책을 읽 으로",
            "한 주 어학 연수",
            "파일이 있 으로",
            "주 어도비",
        ):
            self.assertEqual(self.check.find(s), [], s)

    def test_inflection_and_word_edges(self):
        for s in (
            "많이 웃으시대요.",
            "할머니가 편찮으시대.",
            "작은 원을 그리고 나서 색칠했다.",
            "이미지 패밀리가 있다.",
            "구지면에 도착했다.",
            "무사이야브가 말했다.",
        ):
            self.assertEqual(self.check.find(s), [], s)
        self.contrast("그는 늘 으시대고 다녔다.", "그는 늘 으스대고 다녔다.")
        self.contrast("무사이 도착했다.", "무사히 도착했다.")
        self.contrast("구지 쓸 필요가 없다.", "굳이 쓸 필요가 없다.")
        self.contrast("그는 쉬었다. 그리고 나서 갔다.", "그는 쉬었다. 그러고 나서 갔다.")

    def test_internal_gap_in_short_inflected_nouns(self):
        forms = "풍선을 풍선은 풍선이 풍선의"
        vocab = self.check.document_vocabulary([forms, "풍 선도 날아갔다."])
        found = self.check.find("풍 선도 날아갔다.", vocabulary=vocab)
        self.assertEqual([h["after"] for h in found], ["풍선도"])
        self.assertEqual(
            self.check.find_boundary("풍", "선도 날아갔다.", vocabulary=vocab)[0]["after"],
            "풍선도",
        )
        for txt in ("풍 선가", "풍 선를", "풍선도"):
            self.assertEqual(self.check.find(txt, vocabulary=vocab), [])
        for samples in ([forms.split()[0]] * 8, [forms, "풍 선도", "풍 선도"]):
            v = self.check.document_vocabulary(samples)
            self.assertEqual(self.check.find("풍 선도", vocabulary=v), [])
        v = self.check.document_vocabulary(["방안은 방안을 방안의 방안에서 방안도"])
        self.assertEqual(self.check.find("방 안이 조용했다.", vocabulary=v), [])

    def test_quantity_and_route_context(self):
        v = self.check.document_vocabulary(["개미는 개미가 개미도 개미를 미국을 미국의 미국은 미국에"])
        for text in ("10개 미만", "미 국도 12번"):
            self.assertEqual(self.check.find(text, vocabulary=v), [])
        self.assertEqual(self.check.find_boundary("미", "국도 12번", vocabulary=v), [])
        self.assertEqual(self.check.find("미 국도 참여했다.", vocabulary=v)[0]["after"], "미국도")

    def test_ocr_spelling_with_suffixes(self):
        self.contrast("직접 겪은 경혐을 적었다.", "직접 겪은 경험을 적었다.")
        self.contrast("왜나하면 어렵기 때문이다.", "왜냐하면 어렵기 때문이다.")
        self.contrast("프로그램밍 언어", "프로그래밍 언어")
        for sample in ("프로그램 이름", "환경혐오", "`경혐`"):
            self.assertEqual(self.check.find(sample), [])
        self.assertEqual(KoreanChecker(ignore=["경혐"]).find("경혐을"), [])

    def test_recognition_context(self):
        self.contrast("음석 인식의 잇점을 비교했다.", "음성 인식의 이점을 비교했다.")
        self.assertEqual(self.check.find("음석이라는 이름"), [])

    def test_korean(self):
        for bad, good in [
            ("많지 않 는다.", "많지 않는다."),
            ("공책를 집로 보냈다.", "공책을 집으로 보냈다."),
            ("서울으로 가는 버스은?", "서울로 가는 버스는?"),
            ("파일으로 스트림를 열었다.", "파일로 스트림을 열었다."),
            ("몇일 뒤에 연락할께요.", "며칠 뒤에 연락할게요."),
            ("소설을 읽는데 두 시간이 걸렸다.", "소설을 읽는 데 두 시간이 걸렸다."),
            ("책 스물세권을 샀다.", "책 스물세 권을 샀다."),
            ("현금으로 진료비를 결재했다.", "현금으로 진료비를 결제했다."),
        ]:
            with self.subTest(bad=bad):
                self.contrast(bad, good)

    def test_context_and_word_breaks(self):
        for old, new in (
            ("읽어야할 책이 있을 지 모르겠다.", "읽어야 할 책이 있을지 모르겠다."),
            ("회의중인 사람은 나갈 수 도 있다.", "회의 중인 사람은 나갈 수도 있다."),
            ("공부한지 3년이 되었다.", "공부한 지 3년이 되었다."),
            ("두달 뒤 한가지 방법을 찾았다.", "두 달 뒤 한 가지 방법을 찾았다."),
            ("3주만에 확인하면 안돼요.", "3주 만에 확인하면 안 돼요."),
            ("트리을 표시할 코 드를 만든다.", "트리를 표시할 코드를 만든다."),
            ("프로그 램를 클 래스로 나눴다.", "프로그램을 클래스로 나눴다."),
            ("기록를 두 번 읽었다.", "기록을 두 번 읽었다."),
            ("발생율과 이혼률", "발생률과 이혼율"),
            ("상태을 표시하는데 필요한 표", "상태를 표시하는 데 필요한 표"),
        ):
            with self.subTest(old=old):
                self.contrast(old, new)

    def test_ambiguity_and_protected_examples(self):
        for text in (
            "무한대로 가는 역할뿐이다.",
            "중요한 권한뿐 아니라 책임도 있다.",
            "한 번만이라도 좋다. 몇 분만 더.",
            "강의를 시작한 지 한 달이 되었다.",
            "일이 잘 안된다. 그 사람이 안됐다.",
            "두 사람의 생각이 한가지다.",
            "일을 하려 했는데 실패했다.",
            "‘두개’는 잘못된 표기다.",
            "도서관에 서 있다.",
            "그는 문 앞에 서 있었다.",
            "운영 체제와 부동 소수점, 매개 변수",
            "수업을 듣는 데 도움이 된다.",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_ocr_context_and_document_isolation(self):
        text = "강아 지를 불렀다."
        self.assertEqual(self.check.find(text), [])
        vocab = self.check.document_vocabulary([text] + ["강아지를 불렀다."] * 8)
        self.assertEqual(self.check.find(text, vocabulary=vocab)[0]["after"], "강아지를")
        self.assertEqual(self.check.find(text, vocabulary=self.check.document_vocabulary([text])), [])
        self.assertEqual(KoreanChecker(ignore=["코 드"]).find("코 드"), [])

    def test_distinct_inflections_in_one_document(self):
        broken = "호랑 이를 보았다."
        vocab = self.check.document_vocabulary(["호랑이가 호랑이는 호랑이와 호랑이의", broken])
        self.assertEqual(self.check.find(broken, vocabulary=vocab)[0]["after"], "호랑이를")
        repeated = self.check.document_vocabulary(["호랑이가"] * 10 + [broken])
        self.assertEqual(self.check.find(broken, vocabulary=repeated), [])
        self.assertEqual(self.check.find(broken), [])
        self.assertEqual(self.check.find("그런 다음 이 장을 읽는다."), [])
        self.contrast("성공할 수 있는 가 능성이 높다.", "성공할 수 있는 가능성이 높다.")

    def test_context_guards(self):
        for old, new in [
            ("저는 방법을 제 안합니다.", "저는 방법을 제안합니다."),
            ("감 안하면 된다.", "감안하면 된다."),
            ("데이터 은", "데이터는"),
            ("프로그램 를", "프로그램을"),
            ("할 수없다.", "할 수 없다."),
            ("아실수도 있다.", "아실 수도 있다."),
            ("할 수 밖에 없다.", "할 수밖에 없다."),
            ("배율때문에", "배율 때문에"),
        ]:
            with self.subTest(text=old):
                self.contrast(old, new)
        for text in (
            "실수도 한다.",
            "실수 없이",
            "모읍니다.",
            "수업을 수없이 들었다.",
            "함수 밖에서는",
            "몇몇 일본 기업",
            "헤메스산맥",
            "제 안에 있어요.",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_context_before_nearest_word(self):
        for old, new in [
            ("제 공합니다", "제공합니다"),
            ("애플리케 이션을", "애플리케이션을"),
            ("정의 하는", "정의하는"),
            ("그 렇지만", "그렇지만"),
        ]:
            with self.subTest(text=old):
                self.contrast(old, new)
        for text in (
            "제 공",
            "한 단계",
            "한 방향",
            "할 수 있다",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        self.assertEqual(
            self.check.find_boundary("가장 유용한 라이브", "러리를 선택했다.")[0]["after"],
            "라이브러리를",
        )

    def test_no_change(self):
        for text in [
            "책을 읽는데 전화가 왔다.",
            "문서를 결재했다.",
            "‘갯수’는 틀린 표기다.",
            "틀린 문장을 보았다. 깨끗히 쓰세요.",
            "몇 시간이 걸리는지 모르겠다.",
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_homonyms_and_corpus_support(self):
        for text in (
            "번역가 이름과 길가 풍경",
            "연필을 집는 동작",
            "코드의 일부로 남는다.",
            "도움을 주신 분들께 감사합니다.",
            "캐롤라이나주",
            "요세푸스 문제",
            "일리가 있다.",
            "실행 코드이 책의 내용",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        self.contrast("책 에게 물었다.", "책에게 물었다.")

    def test_extra_nouns_are_scoped(self):
        self.assertEqual(KoreanChecker(nouns=["다람쥐"]).find("다람쥐을")[0]["after"], "다람쥐를")
        self.assertEqual(self.check.find("다람쥐을"), [])
        with self.assertRaises(ValueError):
            KoreanChecker(nouns=[".*"])
