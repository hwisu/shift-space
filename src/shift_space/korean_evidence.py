"""Use the case endings and conjugations found in one document."""

import re

from .korean_spacing import DERIVED, compatible

# A dictionary form alone does not distinguish a word from a noun phrase.
CASED = re.compile(
    r"([가-힣]{2,}?)(들(?:이|은|을|도|과|의|로|에게|에|에서|만|이다)?|"
    r"으로(?:는|도|부터|써|서)?|로(?:부터|는|도|서|써)?|에(?:게(?:는|서)?|서(?:도|는|의|만)?|는|도|만)?|"
    r"보다|까지|부터|이(?:라고|라는|라도|라면|다|며|고|지만|나|라|니|라서)|입니다|[을를이가은는와과의만도])"
)
CASE_MARKERS = frozenset("이가은는을를와과의에도만로") | {
    "으로",
    "에서",
    "에게",
    "에도",
    "에는",
    "까지",
    "부터",
}
DETACHED = {
    "을",
    "를",
    "은",
    "는",
    "에는",
    "에서도",
    "에서는",
    "에서의",
    "으로",
    "으로는",
    "으로도",
    "으로서",
    "으로부터",
}


def _words(text):
    return frozenset(text.split())


DETERMINERS = _words(
    "이 그 저 한 두 세 네 몇 각 더 다 내 큰 전 이때 물론 그때 수 본 못 잘 모든 다른 우리 저희 이번 다음 어떤 이런 새로운 같은 다시 때 별 또 좀 특히 나 전체 새 난 총 첫 자주 많은 어느 지금 여러"
)
INDEPENDENT = _words(
    "수 팀 병 군 안 밖 옆 앞 뒤 위 중 때 곳 간 방 분 말 일 번 것 후 전 선 날 점 데 쪽 나 사람 명 사이 집 동안 대 물 부분 남 단 미만 이상 이하 미터 시간 이후 이전 이름 문제 개"
)
# 들은/들을 can be forms of 듣다.
ADVERBIAL = _words(
    "처음 보고 자주 많이 듣고 잘못 다시 미리 먼저 직접 전해 함께 주워 가끔 새로 이미 지금 오늘 어제 뒤늦게 전부 아까 우연히 몰래 멀리 일찍 방금 들여 그때 소리 모두 다들 가만히 빨리 바로 내내 똑똑히 자세히 흔히 남몰래"
)


def _attested_apart(left, tail, vocab):
    """Count independent uses, subtracting broken spellings from the evidence."""
    if vocab.ko[tail] - vocab.pairs[left, tail] >= 3:
        return True
    return (
        sum(
            vocab.ko[tail + form] > vocab.pairs[left, tail + form]
            for form in vocab.inflections.get(tail, ())
            if form in CASE_MARKERS
        )
        >= 2
    )


def _derived_gap(left, right, stem, vocab, whole, split):
    if stem == left:
        if left[-1] in "어여로고게을를도한와는지라며아" or left in {
            "함께",
            "이리",
            "그리",
            "마주",
            "계속",
        }:
            return False
        # Some nouns also have verbal uses. Require at least two forms
        # in the same family, e.g. 평가하고 and 평가하는 for 평가 하면.
        return sum(t.startswith(right[0]) for t in vocab.inflections.get(stem, ())) >= 2
    if len(stem) <= len(left) or whole < max(4, 4 * split) or vocab.ko[right] > split + 1:
        return False
    return (
        sum(
            t.startswith(("하", "되", "할", "한", "했", "해", "된"))
            for t in vocab.inflections.get(stem, ())
        )
        >= 3
    )


def _noun_gap(left, right, stem, suffix, vocab, whole, split):
    variants = vocab.inflections.get(stem, ())
    if len(variants) < 3 or (whole + vocab.ko[stem] < 3 and len(variants) < 5):
        return False
    if len(CASE_MARKERS.intersection(variants)) < 3 or not compatible(stem, suffix):
        return False
    if left[-1] in "을를은는" or stem.endswith(("는데", "지만")):
        return False
    tail = stem[len(left) :]
    if tail in INDEPENDENT or right in {"동안", "이상", "이전", "이후", "미만", "있는", "시작", "라면"}:
        return False
    forms = vocab.inflections
    if (
        len(left) > 1
        and left[-1] in "에와의과도가한고로인며서면할여어야지자"
        and len(forms.get(left[:-1], ())) >= 2
    ):
        return False
    if left in {"제", "할"} and vocab.ko[right] > split + 1:
        return False
    if (
        len(left) > 1
        and left[-1] in "고서지어아며에해하도듯한할"
        and tail in {"지", "가", "기", "서", "도", "수", "시", "할"}
    ):
        return False
    if (
        len(left) > 1
        and (len(tail) > 1 or whole < max(8, 5 * split) or len(forms.get(left, ())) >= 3)
        and _attested_apart(left, tail, vocab)
    ):
        return False
    if len(tail) >= 2 and vocab.ko[tail] >= 2 and len(forms.get(tail, ())) >= 2:
        return False
    rare = min(vocab.ko[left], vocab.ko[right])
    return rare <= max(3, whole // 4) or (whole >= max(4, 4 * split) and rare <= 8)


def inflected_gap(x, y, vocab):
    """Check separated endings and internal gaps against this document only."""
    if not 3 <= len(x) + len(y) <= 24:
        return False
    forms = vocab.inflections
    if len(x) >= 2 and y in DETACHED and compatible(x, y):
        return (
            x[-1] not in "로의을를은는가와에고도며면서한던할여야게"
            and (len(CASE_MARKERS.intersection(forms.get(x, ()))) >= 2 or vocab.ko[x + y] >= 2)
            and x not in {"그러나", "없이", "저기", "그렇게"}
        )
    if len(x) > 1 and y in {"들이", "들은", "들을", "들과", "들의", "들에게"}:
        return (
            x not in ADVERBIAL
            and not x.endswith(("는지", "인지", "을지", "한지", "하게", "서도", "에서", "에게", "으로"))
            and len(CASE_MARKERS.intersection(forms.get(x, ()))) >= 3
            and (vocab.ko[x + y] >= 1 or vocab.ko[x] >= 3)
        )
    if len(y) < 2 or x in DETERMINERS:
        return False
    word = x + y
    whole, split = vocab.ko[word], vocab.pairs[x, y]
    if split > max(1, whole // 3) or (x in {"할", "제"} and whole < max(5, 5 * split)):
        return False
    if derived := DERIVED.fullmatch(word):
        return _derived_gap(x, y, derived[1], vocab, whole, split)
    noun = CASED.fullmatch(word)
    if not noun or len(x) >= len(noun[1]):
        return False
    return _noun_gap(x, y, *noun.groups(), vocab, whole, split)
