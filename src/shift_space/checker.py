"""Merge independent language checks with mixed-script rules."""

from __future__ import annotations

from .english import EnglishChecker
from .english import Vocabulary as EnglishVocabulary
from .korean import KoreanChecker
from .korean import Vocabulary as KoreanVocabulary
from .mixed import MixedChecker

MESSAGES = {
    "en.margin": "원본 지면의 여백 용어가 본문에 섞였는지 확인하세요.",
    "en.continuation": "앞뒤 문단이 같은 영어 문장인지 확인하세요.",
    "en.boundary": "줄 끝 하이픈과 다음 문단을 확인하세요.",
    "en.collocation": "관사 다음 단어의 첫 글자가 누락되었는지 확인하세요.",
    "en.repeat": "반복어인지 원문의 열이 섞였는지 확인하세요.",
    "en.article": "뒤따르는 발음과 부정관사를 확인하세요.",
    "en.hyphen": "어절 내부의 하이픈과 공백을 확인하세요.",
    "en.modal": "조동사 뒤 완료형을 확인하세요.",
    "en.context": "앞뒤 표현에 맞는 철자와 띄어쓰기를 확인하세요.",
    "en.ocr": "OCR에서 모양이 비슷한 글자가 바뀌었는지 확인하세요.",
    "en.spelling": "영어 사전과 OCR 혼동 후보를 확인하세요.",
}


class Checker:
    """Select languages and combine their findings at one-based text offsets."""

    def __init__(self, language="both", *, nouns=(), ignore=(), readings=None):
        if language not in ("ko", "en", "both"):
            raise ValueError("Unknown language")
        ignore = tuple(ignore)
        self.mixed = MixedChecker(readings=readings, ignore=ignore) if language == "both" else None
        self.engines = {}
        if language in ("ko", "both"):
            self.engines["ko"] = KoreanChecker(nouns=nouns, ignore=ignore)
        if language in ("en", "both"):
            self.engines["en"] = EnglishChecker(ignore=ignore)

    def document_vocabulary(self, blocks):
        types = {"ko": KoreanVocabulary, "en": EnglishVocabulary}
        profiles = {lang: types[lang]() for lang in self.engines}
        for text in blocks:
            for profile in profiles.values():
                profile.add_text(text)
        return profiles

    def _find(self, method, *text, vocabulary, **options):
        hits = self.mixed.find(text[0]) if method == "find" and self.mixed else []
        for name, engine in self.engines.items():
            profile = vocabulary[name] if vocabulary is not None else None
            for hit in getattr(engine, method)(*text, vocabulary=profile, **options):
                if hit["rule"] in MESSAGES:
                    hit = dict(hit, message=MESSAGES[hit["rule"]])
                hits.append(hit)
        result = []
        end = 0
        for hit in sorted(hits, key=lambda entry: entry["offset"]):
            if hit["offset"] >= end:
                result.append(hit)
                end = hit["offset"] + len(hit["before"])
        return result

    def find(self, text, *, vocabulary=None):
        return self._find("find", text, vocabulary=vocabulary)

    def find_boundary(self, left, right, *, vocabulary=None, interrupted=False):
        """Set interrupted if a figure, code listing or section break separates these texts."""
        return self._find("find_boundary", left, right, vocabulary=vocabulary, interrupted=interrupted)
