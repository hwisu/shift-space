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
    r"보이|나오|나타나|사라지|그러|들어가|지나치|빠르|못지않|일어나|겹치|다루|붙이|"
    r"[가-힣]+(?:스럽|롭|였|했|었|았))"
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


# These long particles and combinations of particles are rarely independent
# words. Do not generalize the rule to bare 이, 가, 와 or an arbitrary 로.
BOUND_TAIL = re.compile(r"에서(?:는|도|만|의)?|에는|으로(?:도|는|만|부터|써|서)?|이(?:라고|라는|라면)")
TOPIC_BASE = re.compile(r".+(?:에서|에게|으로|까지|부터|려|되|겠지|었다|했다|았다)")
CONNECTIVES = frozenset(
    [
        "그러나",
        "따라서",
        "그리고",
        "또는",
        "아니라",
        "반면",
        "만일",
        "만약",
        "이번",
        "왜냐하면",
        "오직",
        "더욱",
        "직접",
        "경우에",
        "조금",
        "대해",
        "없이",
        "앞에",
        "예로",
        "때문에",
        "들어",
        "이런",
        "그런",
        "저런",
        "모든",
        "다른",
        "해당",
        "어떤",
        "각각",
        "물론",
        "관련",
        "각종",
    ]
)


def detached_ending(left, right, following):
    """Use complete, unambiguous endings even when a noun occurs only once."""
    if not 2 <= len(left) <= 20:
        return False
    if right == "는":
        return bool(TOPIC_BASE.fullmatch(left))
    if right == "만" and left.endswith("겠지"):
        return True
    if right not in {"을", "를", "과", "은"} and not BOUND_TAIL.fullmatch(right):
        return False
    if left in CONNECTIVES or left[-1] in "을를은는의고며던할게야한여와해려":
        return False
    # A missing variable after a connective can leave an isolated particle.
    if left.endswith(("에서", "으로", "하면", "다면", "되면", "이면", "거나", "이나", "아서", "어서")):
        return False
    if right in {"을", "를", "과", "은"} and left.endswith(("하다", "이다", "하", "르", "해진", "어진")):
        return False
    if right == "과" and not following.strip():
        return False
    if right == "은" and (
        left.endswith(("쓰인", "만든"))
        or re.match(r" +(?:탄환|총알|조각|반지|목걸이|팔찌|제품|메달|수저|화폐)", following)
    ):
        return False
    if right.startswith("이"):
        return bool(jongseong(left[-1]))
    return compatible(left, right)


def separate_auxiliary(left, right):
    """A frequent contracted spelling cannot invalidate a spaced auxiliary."""
    return left[-1] in "아어여해려워줘춰눠켜쳐봐" and right.startswith(
        ("드리", "드린", "드릴", "드립", "드려", "드렸")
    )


# A free noun can end in 하 (e.g. 지하). Limit short stems and exclude
# common nouns before interpreting a detached syllable as an ending.
HA_ENDING = re.compile(r"게(?:도)?|고|는|기|지|든지|곤|려면|도록|면서|므로|겠습니다|겠다는|겠다")
SHORT_HA = frozenset(
    [
        "못하",
        "원하",
        "강하",
        "약하",
        "위하",
        "변하",
        "야하",
        "흔하",
        "편하",
        "구하",
        "정하",
        "잘하",
        "통하",
        "피하",
        "속하",
    ]
)
HA_NOUN = re.compile(r"과부하|반지하|대은하|고부하|무부하|하{2,}")


# Match complete stems and endings. A detached past marker must agree
# with its stem, and -으- cannot follow a vowel or final ㄹ.
VOWEL_CLASS = {
    **dict.fromkeys("같많맞받않작좋찾보", "아"),
    **dict.fromkeys(["되", "들", "바뀌", "싶", "얻", "없", "읽", "있", "주"], "어"),
    **dict.fromkeys(["하", "가능하", "필요하"], "여"),
}
TENSE_STEMS = frozenset(["했", "되었", "있었", "없었", "않았", "않겠", "없겠", "있겠"])
PREDICATE_STEMS = VOWEL_CLASS.keys() | TENSE_STEMS | {"보이", "크", "가", "모르"}
INFLECTED_END = (
    r"(?:다(?:고(?:들|는)?|는|면|가|니)?|고|기(?:에)?|지만|지(?:요)?|죠|던(?:데요)?|"
    r"는(?:가|데(?:도|요)?|지(?:도|는|를|에)?)|습니다|습니까|네요|나요|어요|어야|어|을(?:까)?|"
    r"대요|듯(?:이)?|느냐며|거니|으(?:니(?:까요?)?|나|며|면|므로|리라))"
)
TENSE_ENDING = re.compile(r"(?:[았었였셨][었겠]?|겠)" + INFLECTED_END)
CONNECTIVE = re.compile(
    r"으(?:면(?:서(?:도)?)?|니(?:까요?)?|므로|나|며|려(?:면|는|고)?|리라(?:는)?|셨(?:나요|다|습니다))"
)
FINAL_ENDING = re.compile(r"(?:다고(?:들|는)?|다면|는(?:가|데(?:도|요)?|지(?:도|는|에|를)?)|지만요)")
REQUIREMENT = re.compile(r"([아어])(?:도|야(?:만|겠(?:다|다고|지|구나))?)")


def _inflection_gap(x, y):
    if x not in PREDICATE_STEMS:
        return False
    if CONNECTIVE.fullmatch(y):
        return jongseong(x[-1]) not in ("", None, "ㄹ")
    if TENSE_ENDING.fullmatch(y):
        marker = y[0]
        if marker == "겠":
            return not x.endswith("겠")
        if marker == "셨":
            return x in {"하", "보", "주", "가"}
        if x in TENSE_STEMS:
            return marker == "었" and not x.endswith("겠")
        # 보 + 였 is the contracted form of 보이 + 었.
        return (x == "보" and marker == "였") or VOWEL_CLASS.get(x) == {
            "았": "아",
            "었": "어",
            "였": "여",
        }[marker]
    if tail := REQUIREMENT.fullmatch(y):
        return tail[1] == ("어" if x in TENSE_STEMS else VOWEL_CLASS.get(x))
    if x == "하" and y in {"니까요", "면서요"}:
        return True
    return bool(FINAL_ENDING.fullmatch(y))


def predicate_gap(x, y):
    """Use complete stems for short texts, without interpreting a freestanding noun as an ending."""
    if _inflection_gap(x, y):
        return True
    if x.endswith("하") and HA_ENDING.fullmatch(y):
        if x in SHORT_HA or (len(x) >= 3 and not HA_NOUN.fullmatch(x)):
            return True
        if x == "하" and y.startswith("겠"):
            return True
    if x.endswith("하세") and y == "요":
        return True
    if x == "마" and y in {"세요", "십시오"}:
        return True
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
        "서",
        "지",
        "만",
        "해",
        "다",
        "정",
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
        r"(?:과(?:정|일|제|학(?:자)?|목|거|연|제물|실)|은(?:행|하|근|밀))"
        r"(?:들)?(?:[이가을를은는과와에의도만]|에서|으로|까지|처럼|로|이다|하고|한|히)?",
        word,
    ):
        return True
    if re.fullmatch(r"서비스하(?:기|는|며|면|고|다)|지식들(?:[을은이의])?", word):
        return True
    if re.fullmatch(r"도달(?:하[는지고]|했(?:을|다|고)|한|한다|할)|의존적(?:이다|인|으로)", word):
        return True
    if re.fullmatch(
        "(?:서브루틴|서비스|서명|지식|지경|에러|에디터|에이전트|로직|날짜|의존성|의존적|의미|의견|다이어그램|다이제스트|다음|정도|만료|해제)(?:이|을|를|가|은|는|과|와|에|도|의|에서|로)?",
        word,
    ):
        return True
    return bool(
        vocab
        and len(word) >= 3
        and vocab.ko[word] >= 4
        and vocab.ko[m[1]] <= 2
        and vocab.ko[word] > 4 * vocab.pairs[token, m[1]]
    )


def independent_in_context(before, left, token, right):
    """Keep demonstratives, adverbs and verb stems separate from a complete word."""
    if left == "이상" and token == "하지" and re.search(r"(?:^| )더 $", before):
        return True
    # 듣다 before a bound noun can look like a detached plural suffix.
    if token == "들을" and re.match(
        r" +(?:(?:수|줄|기회|필요|때)(?:가|는|도|를|에)?(?![가-힣])|만[하한했])", right
    ):
        return True
    if token == "들은" and re.match(r" +(?:대로|바로는|적이|적은|적도|후에)(?![가-힣])", right):
        return True
    if left == "미" and token == "국도":
        return bool(re.match(r" +[0-9]", right))
    if left == "의" and token == "해" and re.search(r"[a-zA-Z0-9)]$", before):
        return True
    if left == "알" and token == "게":
        return bool(re.match(r" +(?:뭐|무엇|없|있|아니|아냐|많|남|별로|하나)", right))
    if token == "한" and re.match(
        r" +(?:번|개|가지|명|대)(?:[을를은는이가에와과의도만]|으로|까지|마다|씩)?(?![가-힣])", right
    ):
        return True
    if left == "다" and token == "만" and re.match(" 든(?: |$)", right):
        return True
    if left == "하나" and token == "가" and re.search("[을를] $", before):
        return bool(re.match(" 진다(?![가-힣])", right))
    if token == "가" and left.endswith("는") and re.match(r" (?:능성|장 |운데)", right):
        return True
    if token == "서" and left.endswith("에"):
        return bool(re.match(r" +(?:있|계|기다|바라|지켜|걸어|말하|서성|서있|그를|손을)", right))
    if token == "서는" and left.endswith("에") and re.match(r" +(?:일|사람|자세|순간|것|모습)", right):
        return True
    if token == "다" and left.endswith(("것이", "않는")) and right.startswith(" "):
        return True
    if left == "다음" and token == "이":
        if before.endswith("그런 "):
            return True
        # A following demonstrative can introduce a second noun phrase.
        if re.match(r" +[가-힣]{2,} +[가-힣]+(?:을|를|의|은|는|이|가|에)(?![가-힣])", right):
            return True
        return bool(
            re.match(
                r" +(?:[A-Za-z0-9]|[가-힣]+(?:을|를|은|는|와|과|의|에|로|들|이|가)(?![가-힣])|단계|값|문제|두 |세 |중에서)",
                right,
            )
        )
    if token == "다" and left.endswith(("이", "가")):
        return bool(
            re.match(
                r" +(?:끝|되|떨어|모[이였]|팔[리렸]|사라|남|지나|없|마[르른]|깨[졌지]|도착)",
                right,
            )
        )
    if token == "서" and left.endswith(
        ("떨어져", "물러나", "나와", "다가가", "올라가", "내려가", "비켜", "나란히")
    ):
        return bool(re.match(r" +(?:있|계|기다|바라|지켜|말하|손을)", right))
    return False


# Only used between consecutive prose paragraphs. A short line like a title
# or a single label gives much less evidence than a running sentence.
BOUNDARY_PARTICLE = re.compile(
    r"이|가|을|를|은|는|과|와|의|에|에서(?:도|는)?|에게(?:도|는)?|으로(?:도|는)?|로(?:도|는)?"
)
DEMONSTRATIVE = re.compile(
    r"이 (?:[0-9A-Za-z]|[가-힣]+(?:은|는|가|이|도|의|들|과|와|에|로|에서|까지)(?![가-힣])|"
    r"책|글|말|장[ 에을의]|사람|경우|문제|방법|결과|과정|부분|문장|프로그램|예제|코드|함수|파일|시스템|변수|작업|그림|표[ 를의에]|두 |세 |한 )"
)
POSSIBILITY = re.compile(
    r"(?:있|없)(?:다|고|는|는지|는지를|다는|도록|음을|게|지만|습니다|었다|거나|거든요|을까|을까요|을|으므로|겠지만|어요|기|어야|어도|으면|어서|다고)"
)


def prose_boundary(left, right, x, y, vocab, *, known_noun=False):
    """Return the expected surface form at a likely wrap in running text."""
    if (
        len(left) < 12
        or len(left) <= len(x) + 3
        or not re.search("[가-힣] ", left)
        or not left.endswith(" " + x)
        or left.endswith("예를 들어")
    ):
        return None
    tail = right[len(y) :]
    if not tail or tail[0] not in " .?!,…”’":
        return None
    if (
        x == "수"
        and re.search("[가-힣] 수$", left)
        and POSSIBILITY.fullmatch(y)
        or jongseong(x[-1]) == "ㄹ"
        and re.match(r"(?:수(?:도|가)? (?:있|없)|때(?: |,))", right)
        or (x, y) in {("좀", "더"), ("둘", "다")}
        and tail.startswith(" ")
        and len(right) >= 12
    ):
        return x + " " + y
    word = x + y
    if (
        y == "다"
        and tail.startswith((".", "!", "?", "…"))
        and x[-1] in "한간진낸온는된인하이였않없맞겼랐웠"
    ):
        return word
    if x.endswith("는") and y == "가" and tail.startswith(("?", ".")):
        return word
    if x == "위" and y in {"해", "한", "하여", "해서"} and re.search("[을를] 위$", left):
        return word
    if y in {"게", "게도", "게는"} and x in {
        "아이에",
        "사람에",
        "나에",
        "너에",
        "그에",
        "우리에",
        "자신에",
        "모두에",
    }:
        return word
    if len(tail) < 3 or not re.match(" [가-힣]", tail):
        return None
    if y == "도" and x == "수" and tail.startswith((" 있", " 없")):
        return word
    if x in {"같", "없", "많"} and y == "이":
        return word
    if not BOUNDARY_PARTICLE.fullmatch(y) or not compatible(x, y):
        return None
    if (
        y == "이"
        and DEMONSTRATIVE.match(right)
        and not re.match("이 (?:많이 |같이 |잘 |[가-힣]+(?:지는|되는|다는|있어|하는|되는지) )", right)
    ):
        return None
    if y == "가" and re.match(
        "가 (?:나 |다 |보[자고니아]|보세요|서[라자]|있[어다]|버리|버린|버렸|주[라었]|봐|본 |야 )", right
    ):
        return None
    if y == "와" and re.match("와 (?:보|서|있|주|봐|본|달|야)", right):
        return None
    if x in {"더", "못", "잘", "또", "늘", "다", "할", "될", "큰", "한", "각", "이런", "그런"}:
        return None
    if x[-1] in "을를은는의와과" or x.endswith(
        ("하고", "하고도", "하며", "지만", "하는", "한다", "합니다")
    ):
        return None
    if known_noun or x in {"것", "때", "그", "이", "제", "무엇"} or x.endswith("들"):
        return word
    if (
        vocab
        and not vocab.pairs[x, y]
        and (
            vocab.ko[word]
            or len(vocab.inflections.get(x, ())) >= 2
            or len(x) >= 2
            and y in {"가", "이"}
            and re.match(
                " (?:있|없|좋|나쁘|늘|줄|발생|필요|중요|많|된다|되면|아니|높|낮|되었|생기|일어나|어렵)",
                tail,
            )
            or len(x) >= 2
            and y in {"을", "를", "에", "의", "으로", "에서", "는", "은"}
        )
    ):
        return word
    return None
