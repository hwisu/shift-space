"""Corroborate broken Korean words using endings and within-document evidence."""

import re

from matchum import jongseong

PASSIVE = re.compile(
    r"(?:만들어|이루어|떨어|주어|길어|나누어|적어|많아|높아|낮아|좋아|빨라|무너|달라|밝혀|알려|쓰여|"
    r"정해|나빠|복잡해|간단해|가능해|분명해|어려워|쉬워|가까워|없어|전해|이어|놓여)"
    r"(?:지(?:다|고|는|면서|는데|지|며|게|면|도록|기|므로|는지|기도|기만)|진(?:다|다고|다는|다면)?|"
    r"져(?:서|야|도)?|졌(?:다|고|던|지만|으며|을)|질|집니다)"
)
ENDING = re.compile(
    r"(?:고|게|다|다고|다는|다면|고도|기|지|지만|지도|는|는데|는지|니|도록|려고|므로|"
    r"을까|으므로|면서|거나|습니다|습니까|겠지만|었을|었다|다가|더라도)"
)
PREDICATE = re.compile(
    r"(?:그렇|이렇|어떻|어렵|다르|모르|같|쉽|높|많|알|있|없|작|않|좋|싶|"
    r"보이|나오|나타나|사라지|그러|들어가|[가-힣]+(?:스럽|롭|였|했|었|았))"
)
DERIVED = re.compile(
    r"([가-힣]{2,15}?)(하(?:고|게|다|는|지|기|던|면서|며|여|면|도록|기만|니까|니|려면|거나|지만|는지|려고|므로|겠지만|는데|겠습니다)|"
    r"합니다|했(?:을|던|다면|고|다|으므로|는데|지만|습니다|어|다고|는지|다는|다며)|해(?:서|도|야|야만)?|"
    r"한(?:다|다고|다면|다는|다거나|다며|다는지|다는데)|할(?:지|수록)?|"
    r"되(?:기|고|는|지|면|도록|면서|므로|어|어야|었다|었고|었지만|었을|어도|어서|며|려면|는지|는데)|"
    r"된(?:다|다고|다면|다는)|됩니(?:다|까))"
)
POSTPOSITION = re.compile(
    r"(?:(?:으)?로(?:서|써|부터|는|도|만)?|들(?:의|은|이|을|로|과|도|에게|에서|만|이다)?|"
    r"이(?:고|지만|다|란|라는|라고|므로|면|며|어서|었다|나|라면|라서|라|죠)|"
    r"에서(?:는|도|만|의)?|에게(?:는|도|서|만)?|에도|에는|까지|은|는|을|를|와|과|의|에|도|만|가|이)"
)
# The same spelling can end a complete word or begin an independent phrase.
INDEPENDENT = frozenset(
    [
        "들",
        "들은",
        "들을",
        "들이",
        "또는",
        "이",
        "저",
        "그",
        "한",
        "더",
        "또",
        "일",
        "년",
        "다시",
        "될",
        "때",
        "잘",
        "못",
        "번",
        "후",
        "전",
        "중",
        "뿐",
        "수",
        "수도",
        "내",
        "줄",
        "게",
        "지",
        "데",
    ]
)


def compatible(stem, suffix):
    final = jongseong(stem[-1])
    if suffix.startswith(("으로", "로")):
        return suffix.startswith("으로") == bool(final and final != "ㄹ")
    return suffix not in ("를는가와" if final else "을은이과")


def predicate_gap(x, y):
    """Use complete stems for short texts, without interpreting a freestanding noun as an ending."""
    if x.endswith("는") and y == "데":
        return False
    if x == "이" and y.startswith("어"):
        return False
    if x.endswith(("스럽", "그렇", "않았", "되었", "했", "었", "였")) and ENDING.fullmatch(y):
        return True
    return bool(PASSIVE.fullmatch(x + y) or PREDICATE.fullmatch(x) and ENDING.fullmatch(y))


def corroborated(x, y, vocab, *, at_break=False):
    """Three kinds of support: matching inflection, postposition, or strongly asymmetric usage."""
    word = x + y
    if len(word) > 20 or y == "데" and x.endswith("는") or y in {"사이", "밖에", "때문에"}:
        return False
    if x in {"잘", "못", "안", "각", "매", "온", "첫", "그런"} or (x == "한" and y != "다"):
        return False
    if x + " " + y in {"프론트 엔드", "백 엔드", "상관 없다"}:
        return False
    counts = vocab.ko
    n, split = counts[word], vocab.pairs[x, y]
    if len(word) >= 4 and y not in {"한", "할", "해", "게", "도"} and (m := DERIVED.fullmatch(word)):
        stem = m[1]
        if stem[-1] not in "로을를의가이은는도만와과며에고한할서보다면해어아될던시수":
            variants = vocab.inflections.get(stem, ())
            if (
                n >= max(2, 3 * split)
                or len(variants) >= 3
                and counts[stem + "하는"] + counts[stem + "되는"] + counts[stem + "한다"] >= 2
            ):
                return True
    if (
        (n >= 2 or len(vocab.inflections.get(x, ())) >= 3)
        and POSTPOSITION.fullmatch(y)
        and x[-1] not in "을를의은는가이와과며고게할한해서수전면"
        and compatible(x, y)
        and y not in {"들", "들이", "들은", "들을"}
        and (at_break or y not in {"도", "가", "이", "만", "와", "과"})
        and (len(x) > 1 or at_break or len(y) > 1)
    ):
        return True
    if n < 3 or y in INDEPENDENT or x in {"이", "한", "두", "저", "그", "나", "수", "내", "더", "각"}:
        return False
    if at_break and split == 0 and min(len(x), len(y)) == 1 and y not in {"이", "가", "와", "도", "만"}:
        return True
    if n < 4 * split or len(x) > 1 and x[-1] in "은는을를의와과도에고게만":
        return False
    rare = min(counts[x], counts[y])
    return min(len(x), len(y)) <= 2 and (rare <= 3 or min(len(x), len(y)) == 1 and rare <= 10 and n >= 6)


def next_word_stronger(token, right, vocab):
    """Prefer the start of a broken lexical word to an apparent loose particle."""
    if token not in {
        "의",
        "에",
        "로",
        "에서",
        "날",
        "도",
        "가",
        "이",
        "와",
        "과",
        "를",
        "는",
        "을",
        "은",
    }:
        return False
    m = re.match(" ([가-힣]+)", right)
    if not m:
        return False
    word = token + m[1]
    if re.fullmatch(
        "(?:에러|로직|날짜|의존성|의미|의견)(?:이|을|를|가|은|는|과|와|에|도|의|에서)?", word
    ):
        return True
    return bool(
        vocab
        and len(word) >= 3
        and vocab.ko[word] >= 4
        and vocab.ko[m[1]] <= 2
        and vocab.ko[word] > 4 * vocab.pairs[token, m[1]]
    )
