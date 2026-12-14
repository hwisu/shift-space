"""Opt-in offline Korean proofreading for plain text and adjacent paragraphs."""

from __future__ import annotations

import re
from collections import Counter

import matchum

from .common import EXAMPLE, PROTECTED, _finding
from .korean_evidence import inflected_gap
from .korean_spacing import (
    POSTPOSITION,
    corroborated,
    detached_ending,
    independent_in_context,
    next_word_stronger,
    predicate_gap,
    prose_boundary,
    separate_auxiliary,
)

KO_TOKEN = re.compile("[가-힣]+")
PUNCT_GAP = re.compile(
    r"(?:(?<=[다요죠까네오니군야자어지나])[.!?]|(?<=[가-힣]),)"
    r"(?=[가-힣])(?!라고|라는|라며|라니|라서|라면|라던|이라고|이라는|였[다던고]|으로|에서는|까지|[은는이가을를과와의에로](?![가-힣]))"
)
# Explicit strong forms also work in short texts without frequency evidence.
BARE_NOUN = re.compile(
    r"(?:가능성|날짜|서브루틴|서비스|서명|지식|지경|에러|에디터|에이전트|다이어그램|다이제스트|의견|만료|해제|의존성|로직|클라이언트|인스트럭션|포인터|디스크|키보드|애플리케이션|앱|라이브러리|프레임워크|브라우저|아키텍처|프로젝트|파일|버그|"
    r"컴파일러|디렉터리|패키지|버전|저장소|원소|문서|지하철역|연구자|연구소|"
    r"레지스터|프롬프트|인덱스|연산자|해시테이블|리뷰어|어셈블리어|하이퍼링크|"
    r"도메인|토폴로지|매크로|편집기|아이디어|사무실|고양이|"
    r"독자|장점|단점|방향|질문|문장|출판물|선택지|단계|실험|사례|예시|"
    r"프로그래머|함수|방법|방식|소리|변수|명령어|테스트|시스템|인터페이스|경우|문제|부분|알고리즘|컴퓨터|메모리|소프트웨어|하드웨어|데이터|문자열|클래스|객체|코드|"
    r"프로그램|프로그래밍|프로세서|프로세스|네트워크|개발자|사용자|이야기|메서드|메시지|데이터베이스|"
    r"엔지니어|대한민국|도서관|도서관장|대학원생|대학생|어린이|학생들|초등학교|고등학교|선생님|"
    r"우리나라|맞춤법|띄어쓰기|한국어|한글|영어|이메일|인터넷|스마트폰|자전거|자동차|지하철|"
    r"책임자|작업자|출판사|번역자|편집자|관계자|소비자|홈페이지|도움말|환경설정)"
)
NOUN = re.compile(
    BARE_NOUN.pattern
    + r"(?:들)?(?:에게서|으로부터|에만|까지|까지는|을|를|의|은|는|이|가|으로|로|에도|에|에서|부터|도|와|과|처럼|마다|만|이다|입니다|에게|에는|에서는|에서의|라고)?"
)
FORMS = re.compile(
    r"(?:(?:있|없|된|했|한|같|싶|않|받|좋|알|모른|보인|말했|보았|되었|했었)다(?:가|면|고|는|는지|거나|니|면서|지만)?|"
    r"(?:있|없|않|하|되)는(?:지|데|가)?|(?:있|없|맞|좋|않|같|했|되었|있었|없었)습니다|"
    r"(?:합|됩|아닙|입)니다|아니다|아니라|그리고|그러나|따라서|이러한|어떻게|실제로|하지만|때문에|"
    r"왜냐하면|마찬가지로|일반적으로|있도록|이렇게|그렇게|얼마나|앞으로|여전히|마지막|"
    r"오로지|그다지|충분히|만들어(?:내(?:는|다|고|기|지|며|면|야|려면)|낸(?:다|다는|다고)?|냈(?:다|고|던|습니다))|"
    r"만들(?:어|고|어야|어도|기|면|지|려면|어서|거나|었을|었다)?|만든(?:다|다면|다는|다고)?|필요(?:한|할|하다|합니다|하다고|하면|했다)|나머지|지금까지|하나(?:는|만|로)|새로운|다음(?:과|의|을|에|이)?|않는다|때문(?:이다|입니다|이죠|에|이므로)|것(?:이다|입니다|을|은|으로|이지만|이라고|이라고는|이기|이고|이므로|까지)|"
    r"우리(?:가|는|를|의)|다른|다만|모든|대부분(?:의|을|은|이)?|하나(?:의|를|가))"
)
QUESTION_WORD = re.compile(
    r"(?:무엇(?:을|이|은|과|으로|이든)?|어디(?:로|서|서부터|에서|에서는|든지)?|"
    r"누구(?:에게|에게나|든지)?|(?:어디|누구)(?:나|를|가|는|와)|"
    r"(?:무엇|어디|누구)(?:에|의|도|부터|까지|에도|에는|인지|인가|일까|일까요))"
)
# Legitimate phrases can coexist with a much more frequent single word.
AMBIGUOUS = frozenset(
    """그 대로|이 대로|그 때|이 때|그 중|그 외|그 것|이 것|저 것|한 번|한 가지|한 편|
한 쪽|한 데|그 런|그 날|이 날|이 중|그 다음|이 전|이 후|한 순간|좀 더|둘 다|큰 일|
못 하다|할 수|하는 데|되는 데|있는 지|따라 서로|소리 들을|한 동안|잘 하는|잘 한다|
이 상|이 하|이 와|이 는|그 는|그 가|이 가|그 리|이 고|한 국|사 용|한 글|것 이|
그 를|이 를|이 에|이 의|때 는|이 도|그 와|그 의""".replace("\n", "").split("|")
)
PARTICLE = re.compile(
    r"(?:을|를|의|에서|에게|로부터|으로부터|에서의|에서도|에서는|으로|으로서|으로써|"
    r"이라면|이라는|이라고|입니다|이었다|이었다면|였다|입니다만|들이다|들의|들을|들은|들이|에|은|는)"
)
SUFFIX = re.compile(
    r"(?:[하되](?:는|고|기|며|지|면|게|므로|려면|거나|면서|도록|여|어|지만)|"
    r"한(?:다|다고|다는|다면|다거나)?|할|(?:했|되었|됐)(?:다|던|지만|다고))"
)


# Require the whole form. A particle alone is not evidence of a broken word.
PREDICATE = re.compile(
    r"(?:(?:제공|정의|포함|이용|사용|구현|구성|연결|생성|저장|호출|설명|작성|출력|"
    r"확인|이해|계산|지정|설정|조사|분석|표시|개발|관리|선택|정리|변경|실행|적용|"
    r"실험|시작|종료|도착|완성|판매|발표|발생|발견|표현|분리|제시|검토|처리|검사|"
    r"동기화|제한|추가|초과)"
    r"(?:하(?:는|게|여|자|면|지|고|기|기만|므로|지만|도록|려면|면서|거나|며|라고|더라도|는데|는지|려는|겠습니다)?|"
    r"할(?:지|수록)?|한(?:다|다고|다는|다면|다거나|다는지)?|해(?:야|도|서)?|합니다|합니까|하세요|하십시오|"
    r"되(?:는|면|지|고|기|었(?:다|고|지만)|어(?:야|서|도)?|며|려면|므로|거나|면서)|"
    r"된(?:다|다고|다는|다면)?|됩니다|했(?:을|다|고|던|습니다|지만|다는))|"
    r"(?:가능|명확|중요|단순|정확)하(?:다(?:고|는|면)?|게|지|지만|므로|면|고|며)|"
    r"(?:가능|명확|중요|단순|정확)(?:할|한|합니다)|"
    r"그렇지만|무엇인가|뿐이다|주어(?:진|지는|졌다|졌을|집니다|지면))"
)


# Count distinct inflections, not repeated copies of the same token. A book can
# supply the lemma even when the exact inflected form never occurs intact.
INFLECTION = re.compile(
    r"([가-힣]{2,16}?)(들(?:에게|부터|까지|에서|에게서|의|이|은|을|과|도)?|에서는|에서|에도|으로|으로부터|"
    r"에게|이다|이고|이며|이라면|은|는|을|를|이|가|의|에|과|와|도|만|까지|부터|"
    r"하(?:고|기|게|여|지만|지|는|면|려고|려면|면서|거나|며|도록|므로|겠지만)|"
    r"해(?:야|서|도)|한(?:다|다면|다고|다는)?|할|했다|합니다|하다|하게|되(?:어|는|면|지|고|기)|"
    r"된(?:다|다면|다는)?|되었다|됩니다)"
)
SINGLE_PARTICLES = frozenset("은는을를이가의에과와도만")


class Vocabulary:
    """Word, pair and inflection evidence from one document."""

    def __init__(self):
        self.ko = Counter()
        self.pairs = Counter()
        self.inflections = {}

    def add_text(self, text):
        """Index a paragraph without crossing its boundary."""
        previous = None
        for m in KO_TOKEN.finditer(text):
            token = m[0]
            if token not in self.ko and (parts := INFLECTION.fullmatch(token)):
                self.inflections.setdefault(parts[1], set()).add(parts[2])
            self.ko[token] += 1
            if previous and text[previous.end() : m.start()] == " ":
                self.pairs[previous[0], m[0]] += 1
            previous = m


def _words(text):
    return frozenset(text.split())


# Avoid merging a determiner, an auxiliary or a second independent word.
STANDALONE = _words("""
대부분 알고리즘 프로세스 시스템 프로그램 환경 이 그 한 코드 변수 함수 사용자 모델 데이터 문제 배열 구조
자료 경우 객체 형태 내용 결과 메서드 컴퓨터 표 파일 예 책 사람 정의 집 입력 글 때 영어
""")
AUXILIARIES = _words(
    "보자 봅시다 보겠습니다 보세요 드립니다 주었다 주세요 준다 주고 주기 주는 줍니다 준 줘야 볼 보면 봤다"
)
COMPOUNDS = re.compile(
    r"(?:이 메일|환경 설정|정규 표현식|부동 소수점|데이터 (?:센터|타입)|운영 체제|연습 문제|집적 회로|"
    r"객체 지향|딥 러닝|머신 러닝|인구 조사|오픈 소스|자료 구조|메타 프로그래밍|빅 엔디언|리틀 엔디언|"
    r"빠른 정렬|바이트 열|작업 부하|유지 보수|확률 변수|기약 분수|행 우선|열 우선|하드 디스크|"
    r"매개 변수|컴퓨터 과학|기계 학습|컴파일 타임|의사 결정|런 타임|우선 순위|"
    r"검색 엔진|평균 제곱|다중 선형|참고 문헌|(?:전방|후방) 탐색|의사 소통|상호 운용|"
    r"요구 사항|상호 작용|연립 방정식|허블 상수|웹 (?:사이트|페이지)|주 기억장치|버전 업)"
)
LEFT_WORDS = _words("한 두 세 몇 그 저 이 더 새 될 할 못 잘 제 큰 각 첫 나 네 내 다른 안 수")
RIGHT_WORDS = _words("수 더 다 것 지 때 바 일 듯 중 후 전 뿐 안 만 이 가 와 과 고 수도 나 말 때문에")
STANDALONE_NEXT = _words("이 한 가 그 또 다 하나 표 의 때 과 와 수")
COUNTERS = _words("글 국 가지 달 일 영 번 줄 개 쪽 장 차례 편")
LONG_PARTICLES = _words(
    "에서는 에도 에는 에서 에서도 에서의 으로도 으로는 으로서 으로써 에서만 이라는 이라고"
)


def _split_noun(x, y, vocab):
    """Use several inflections of a noun to recognize a rare internal gap."""
    if (
        len(y) < 2
        or x in LEFT_WORDS
        or y in RIGHT_WORDS
        or len(x) > 1
        and x[-1] in "을를가이의도고은는만과와에한할로서면해지어아"
        or min(vocab.ko[x], vocab.ko[y]) > 3
        or vocab.pairs[x, y] > 1
        or y[-1] not in SINGLE_PARTICLES
        or y[:-1]
        in {
            "안",
            "밖",
            "옆",
            "속",
            "앞",
            "뒤",
            "위",
            "중",
            "때",
            "곳",
            "일",
            "수",
            "간",
        }
    ):
        return False
    stem = x + y[:-1]
    forms = vocab.inflections.get(stem)
    if not forms or len(forms & SINGLE_PARTICLES) < 4:
        return False
    # Two independently attested words can be a legitimate noun phrase.
    if len(x) > 1 and len(y) > 2 and vocab.ko[x] and vocab.ko[y[:-1]]:
        return False
    wrong = "를는가와" if matchum.jongseong(stem[-1]) else "을은이과"
    return y[-1] not in wrong


DURATION_DE = re.compile(
    r"(?<=[가-힣])는데(?= +(?:(?:약|겨우|무려) +)?"
    r"(?:\d+(?:\.\d+)?|몇|한|두|세|네|다섯|여섯|열) *(?:초|분|시간|일|주|개월|달|년)"
    r"(?:이|가|이나|나|씩|도)? +(?:걸[리렸린릴려립]|소요[된되됐됩]))"
)
PURPOSE_DE = re.compile(
    r"(?<=[가-힣])(?<![했됐었았였])는데(?= +(?:필요한|필요하|필요했|필요로 +하|쓰이는|쓰인다|사용되는|사용되었|사용된다|사용될 +수|사용한다|도움을 +[주준줄]|도움이|성공하[면는]|유용하|유용했|성공했|실패했|드는 비용|드는 시간|걸리는 시간|걸린 시간|걸린다|얼마나 걸|소요되는|소요된))"
)


def _restore_de(joined, right):
    """Resolve a misplaced space in a single edit, using the same cues as intact 는데."""
    if joined and joined.endswith("는데"):
        start = len(joined) - 2
        if any(rule.match(joined + right, start) for rule in (DURATION_DE, PURPOSE_DE)):
            return joined[:start] + "는 데"
    return joined


# A split negative auxiliary competes with the upstream 않 -> 안 spelling
# rule. Use the preceding connective and the entire ending as evidence.
NEGATIVE_LINK = re.compile(r"[가-힣](?:지(?:는|도|만)?|진|치) $")


def _context_join(left, x, y):
    if x == "않" and y in {"아", "아서", "아요"} and NEGATIVE_LINK.search(left):
        return x + y
    if x == "에이전" and re.fullmatch("시들(?:이|을|은|의|과|도|에|에게)?", y):
        return x + y
    if (
        x == "조"
        and re.fullmatch("건들(?:이|을|은|의|과|도|에)", y)
        and re.search(r"(?:^|\s)(?:이|그|저|모든|여러|다음|어떤|이런|필요한|주어진) $", left)
    ):
        return x + y
    return None


def korean_join(x, y, vocab, *, at_break=False):
    """Suggest a single lexical unit. Do not infer arbitrary pairs in short texts."""
    z = x + y
    phrase = x + " " + y
    if x == "끝" and y in {"으로", "으로의", "으로는", "으로도"}:
        return z
    if phrase == "계속 이어서" or (x == "붙여" and y.startswith("넣")) or separate_auxiliary(x, y):
        return None
    # A main verb can stand apart from its auxiliary. This is independent
    # of the frequency of the joined spelling in the same document.
    if x in {"만들어", "이끌어"} and y.startswith(("내", "낸", "냈", "낼")):
        return None
    if x == "해시" and y.startswith("테이블"):
        return None
    if x in {"무", "어", "누"} and QUESTION_WORD.fullmatch(z):
        return z
    if x == "의" and re.fullmatch(r"존적(?:인|이다|으로|이|이라|이고)?", y):
        return z
    if x == "도" and re.fullmatch(r"달(?:하[는지고]|했(?:을|다|고)|한|한다|할)", y):
        return z
    if x == "서" and re.fullmatch(r"비스하(?:기|는|며|면|고|다)", y):
        return z
    if x == "정" and y in {"도로", "도를", "도는", "도가", "도에", "도라면", "도까지"}:
        return z
    if y == "의" and BARE_NOUN.fullmatch(x):
        return z
    if (
        x in {"전부", "모두", "거의", "대부분", "이미", "벌써", "함께", "아직", "지금", "매우"}
        and y == "다"
    ):
        return None
    if (
        len(x) > 1
        and x.endswith(("아", "어", "여", "고"))
        and re.match("^(있|없|오고|가는|있는|오는|주는|주고|보다)", y)
    ):
        return None
    if (x in STANDALONE or NOUN.fullmatch(x)) and y in STANDALONE_NEXT or y in AUXILIARIES:
        return None
    if y == "미만" and x in {
        "개",
        "명",
        "건",
        "대",
        "권",
        "장",
        "년",
        "일",
        "번",
        "회",
    }:
        return None
    if phrase in AMBIGUOUS or COMPOUNDS.match(phrase) or x.endswith("는") and y == "데":
        return None
    if x == "가" and y in {"장", "운데"}:
        return z
    if x == "한" and y in COUNTERS:
        return None
    if x in {"이", "그", "저", "한", "두"} and y.startswith(
        ("문제", "방법", "소리", "경우", "부분", "함수", "시스템", "방식")
    ):
        return None
    if y in {"을", "를", "은", "는", "과", "와"} and BARE_NOUN.fullmatch(x):
        pair = next(pair for pair in ("을를", "은는", "과와") if y in pair)
        return x + pair[0 if (ord(x[-1]) - ord("가")) % 28 else 1]
    if z.endswith("를") and NOUN.fullmatch(z[:-1]) and (ord(z[-2]) - ord("가")) % 28:
        return z[:-1] + "을"
    if x.endswith(("모습", "연습", "학습", "수습", "실습", "관습")) and y.startswith("니"):
        return None
    if x.endswith(("습", "합", "입", "됩")) and y in {
        "니다",
        "니다만",
        "니까",
        "니까요",
    }:
        return z
    if x.endswith(("습니", "합니", "입니", "됩니")) and y in {
        "다",
        "까",
        "다만",
        "까요",
    }:
        return z
    if (
        x.endswith("에")
        and not x.endswith(
            (
                "앞에",
                "옆에",
                "뒤에",
                "곁에",
                "사이에",
                "위에",
                "가에",
                "안에",
                "밖에",
                "자리에",
                "문간에",
                "가운데에",
                "무대에",
                "길에",
                "끝에",
            )
        )
        and y in {"서", "서는", "서도", "서의", "서만", "서부터"}
        and len(x) > 1
    ):
        return z
    if y == "서" and x.endswith("에"):
        return None
    if x.endswith("까") and y in {"지", "지도", "지는"} and len(x) > 1:
        return z
    if NOUN.fullmatch(z) or FORMS.fullmatch(z) or PREDICATE.fullmatch(z):
        return z
    if y == "다" and x.endswith(
        (
            "었",
            "했",
            "였",
            "됐",
            "왔",
            "았",
            "되었",
            "않았",
            "있었",
            "겠",
            "합니",
            "습니",
            "입니",
        )
    ):
        return z
    if predicate_gap(x, y):
        return z
    if not isinstance(vocab, Vocabulary):
        return None
    freq = vocab.ko
    n = freq[z]
    if _split_noun(x, y, vocab) or inflected_gap(x, y, vocab):
        return z
    if len(x) > 1 and y in LONG_PARTICLES and freq[x] >= 3 and x[-1] not in "도의로는를에과와고가이은을":
        return z
    if (
        len(x) > 1
        and x[-1] not in "을를에가과와도고로는은의게해면서야지어이아한라만수시"
        and (
            SUFFIX.fullmatch(y)
            or re.fullmatch(r"해(?:서|야|도|주|서도)?|합니다|했다|한다고|됩니다|하고|하겠지만", y)
        )
        and freq[x + "하는"] + freq[x + "하다"] + freq[x + "되는"] + freq[x + "한다"] >= 4
    ):
        return z
    if (
        len(x) > 2
        and x.endswith(("하", "되"))
        and y in {"고", "지", "기", "는", "며", "므로", "거나", "려면", "면", "면서", "도록"}
        and freq[x[:-1] + "하는"] + freq[x[:-1] + "되는"] >= 2
    ):
        return z
    if (
        n < 4
        and len(z) >= 4
        and min(freq[x], freq[y]) <= 2
        and vocab.pairs[x, y] <= 1
        and x not in LEFT_WORDS
        and y not in RIGHT_WORDS
        and x[-1] not in "을를가이의도고은는만과와에한할로서면해지어아"
        and (parts := INFLECTION.fullmatch(z))
        and len(variants := vocab.inflections.get(parts[1], ())) >= 4
        and parts[2] not in variants
    ):
        stem, tail = parts.groups()
        # Splitting inside a noun is strong evidence. Separating a verb
        # ending needs additional proof that this stem takes the same suffix.
        if len(x) < len(stem) and tail in SINGLE_PARTICLES and len(stem) >= 3:
            return z
        if (
            tail.startswith(("하", "되", "된", "할", "한", "합", "해", "했"))
            and len(x) <= len(stem) + 1
            and not tail.endswith(("한", "할"))
            and sum(v.startswith(tail[0]) for v in variants) >= 2
        ):
            return z
    if (
        (at_break or x not in LEFT_WORDS)
        and (at_break or y not in RIGHT_WORDS or y in ("고", "지", "다"))
        and corroborated(x, y, vocab, at_break=at_break)
    ):
        return z
    if not n or y.startswith(
        ("것", "때", "수있", "수없", "대로", "만큼", "밖에", "중인", "중이", "만에")
    ):
        return None
    split = vocab.pairs[x, y]
    if n < max(2, 3 * split):
        return None
    if (
        len(x) > 1
        and not x.endswith(
            (
                "은",
                "는",
                "을",
                "를",
                "에서",
                "의",
                "와",
                "과",
                "도",
                "에",
                "로",
                "고",
                "게",
            )
        )
        and (PARTICLE.fullmatch(y) or SUFFIX.fullmatch(y) and freq[x + "하는"] + freq[x + "되는"] >= 2)
    ):
        return z
    if x in LEFT_WORDS or y in RIGHT_WORDS:
        return None
    if min(len(x), len(y)) <= 2 and min(freq[x], freq[y]) <= max(3, n // 10) and n >= max(4, 6 * split):
        return z
    return None


# Limit particle rules to known nouns. Guessing from every final syllable also
# rewrites verbs and proper names. Callers can extend this set for their subject.
NOUNS = frozenset(
    """
사람 학생 친구 선생님 독자 아이 오늘 내일 서울 학교 회사 집 도서관 시간 버스 길
책 글 공책 연필 사과 커피 나무 문장 질문 답변 문제 의자 책상 계획 표 업무 돈
교정 원고 단어 조사 맞춤법 번역 한국어 영어 정리 페이지 데이터셋 스트림 행렬
일람표 매개변수 연결 시리즈 레이어 불변식 테스트 리스트 파일 함수 프로그램
내용 상황 관계 목록 도형 도표 기록 크기 결과물 사진 표준 시각 거리 결과표 트리 상태 그래프 노드 문서 자료 정보 구조 기능 서비스 알고리즘 도구 표현식 배열 명령어
연산자 모델 출력 입력 조건 주소 언어 집합 장치 요청 요소 스택 형태 번호 이론 이름 메모리
결과 데이터 컴퓨터 서버 화면 코드 객체 변수 메서드 클래스 문서 시스템 문자열
""".split()  # noqa: SIM905
)
PARTICLES = ("을를", "은는", "이가", "과와")


def _particle(m):
    noun, given = m.groups()
    # The same syllables can form a noun, a verb or a department name.
    if m[0] in {"번역가", "길가", "집는", "돈가"}:
        return None
    following = m.string[m.end() : m.end() + 18]
    if given == "과" and re.match(r" +(학과|교수|졸업|학생|재학|입학)", following):
        return None
    # A heading followed by “이 책…” and a broken copula both look like
    # a subject particle. Require evidence of a predicate for 이/가.
    if given in "이가" and not re.match(
        r" +(?:있|없|좋|나쁘|되|필요|중요|많|적다|크다|작다|보인|보여|맞다|틀렸|왔다|온다|간다|갔다|끝났|시작)",
        following,
    ):
        return None
    last = matchum.jongseong(noun[-1])
    if given in ("으로", "로"):
        return noun + ("으로" if last and last != "ㄹ" else "로")
    return noun + next(pair[0 if last else 1] for pair in PARTICLES if given in pair)


def korean_checker(nouns=(), ignore=()):
    """Extend the upstream engine on this instance only."""
    terms = NOUNS.union(nouns)
    if not all(re.fullmatch("[가-힣]{1,32}", term) for term in terms):
        raise ValueError("명사는 한글 단어로 입력하세요.")
    checker = matchum.Checker(ignore=ignore)
    checker.add_rule(
        matchum.RegexRule(
            "ko.context-ocr",
            r"(?<!\w)(?:음석(?= +인식)|잇점(?=[을은이의에도]|[^\w]|$))",
            lambda m: "음성" if m[0] == "음석" else "이점",
            "주변 단어와 맞는 표기인지 확인하세요.",
        )
    )
    typos = {"왜나하면": "왜냐하면", "경혐": "경험", "프로그램밍": "프로그래밍"}
    checker.add_rule(
        matchum.RegexRule(
            "ko.ocr",
            r"(?<!\w)(?:왜나하면(?!\w)|(?:경혐|프로그램밍)(?=$|[^\w]|[이은을의과에도만으적임한했하]))",
            lambda m: typos[m[0]],
            "문맥에 맞게 빠지거나 잘못 인식된 글자를 확인하세요.",
        )
    )
    checker.add_rule(
        matchum.RegexRule(
            "ko.particle",
            r"(?<!\w)(" + "|".join(sorted(terms)) + r")(으로|로|[을를은는이가과와])(?!\w)",
            _particle,
            "명사 끝소리에 맞는 조사를 확인하세요.",
        )
    )
    checker.add_rule(
        matchum.RegexRule(
            "ko.duration",
            DURATION_DE.pattern,
            lambda _: "는 데",
            "소요 시간의 대상인 일을 나타내는 ‘데’를 띄어 씁니다.",
            category=matchum.Category.SPACING,
        )
    )
    checker.add_rule(
        matchum.RegexRule(
            "ko.counter",
            r"(?<!\w)((?:열|스물|서른|마흔|쉰|예순|일흔|여든|아흔)"
            r"(?:한|두|세|네|다섯|여섯|일곱|여덟|아홉))(권|명|마리|개|대|살)"
            r"(?=(?:이|가|을|를|은|는|과|와|도|씩|만)?(?!\w))",
            lambda m: f"{m[1]} {m[2]}",
            "수 관형사와 단위 명사를 띄어 씁니다.",
            category=matchum.Category.SPACING,
        )
    )
    checker.add_rule(
        matchum.RegexRule(
            "ko.payment",
            r"(?<!\w)(카드로|신용카드로|체크카드로|현금으로)"
            r"( +(?:[가-힣]{1,10}[을를] +)?(?:모두 +)?)결재(?=하|했|한|할|합)",
            lambda m: m[1] + m[2] + "결제",
            "금액을 지불하는 문맥인지 확인하세요.",
            level=matchum.Level.WARNING,
        )
    )
    for key, pattern, replacement, message in [
        (
            "degree",
            r"(?<!\w)(그|이) +(만큼|뿐|대로)(?=(?:만|도|은|이다|입니다|이며|이라|이니|이었다|인|일|이나|이고)?(?!\w))",
            lambda m: (
                None
                if m[2] == "대로"
                and re.match(
                    r" +(?:위|옆|건너|주변|아래|한복판|가운데|끝|맞은편|너머|건물|변)",
                    m.string[m.end() :],
                )
                else m[1] + m[2]
            ),
            "정도나 상태를 나타내는 한 단어인지 확인하세요.",
        ),
        (
            "only",
            r"(?<!\w)(하나|둘|한 +개|한 +명|두 +개|[0-9]+(?:개|명|건|번|마리)) +밖에(?= +(?:없|안 |남지|못|모르|되지|되질|가지지))",
            lambda m: m[1] + "밖에",
            "수량을 한정하는 ‘밖에’는 붙여 씁니다.",
        ),
        (
            "limited",
            r"(?<!\w)(할|될|갈|볼|올|쓸)뿐(?=(?:이[다며고]|입니다|인|만|이라)?(?!\w)(?! +더러))",
            lambda m: m[1] + " 뿐",
            "관형어 뒤의 의존 명사 ‘뿐’을 띄어 씁니다.",
        ),
        (
            "since",
            r"([가-힣][한된진낸쓴간온본은든난친른])지(?=(?:도|는|가)? +(?:오래(?:다|되|됐|전)|얼마 +(?:안|되지|못)|한참 +(?:되|됐)|(?:어느덧 +)?(?:몇|한|두|[0-9]+) *(?:해|년|달|개월|시간)(?![가-힣])))",
            lambda m: m[1] + " 지",
            "시간의 경과를 나타내는 의존 명사 ‘지’를 띄어 씁니다.",
        ),
        (
            "indirect",
            r"(?<!\w)(할|될|갈|올|볼|쓸) +지(?=(?:도|는|를)? +(?:잘 +)?(?:모르|모른|몰|알|생각|판단|확인|결정|고민|물어|궁금))",
            lambda m: m[1] + "지",
            "간접 의문을 나타내는 어미를 붙여 씁니다.",
        ),
        (
            "elapsed",
            r"([가-힣][한된진낸간쓴온본은든난친른])지(?= +(?:벌써 +|이제 +|만 +|약 +)?(?:\d+|한|두|세|네|몇|다섯|열|수) *(?:분|초|시간|달|개월|주|해|년|일)(?:[이가을은된째만도]|[^\w]|$))",
            lambda m: m[1] + " 지",
            "시간의 경과를 나타내는 의존 명사 ‘지’를 띄어 씁니다.",
        ),
        (
            "interval",
            r"((?:\d+|몇|한|두|세|네|다섯|여섯|일곱|여덟|아홉|열) *(?:초|분|시간|일|주|달|개월|년|번))만(?=에|이다|이었다|입니다|이라서|인 )",
            lambda m: m[1] + " 만",
            "기간이나 횟수가 지난 뒤를 나타내는 ‘만’을 띄어 씁니다.",
        ),
        (
            "possibility",
            r"수 +(도|가|는|만|밖에)(?= +(?:있|없))",
            lambda m: (
                "수" + m[1]
                if m.start() >= 2
                and m.string[m.start() - 1] == " "
                and "가" <= m.string[m.start() - 2] <= "힣"
                and matchum.jongseong(m.string[m.start() - 2]) == "ㄹ"
                else None
            ),
            "의존 명사 ‘수’ 뒤의 조사를 붙여 씁니다.",
        ),
        (
            "obligation",
            # Keep the span local so a preceding "할수있" can be fixed independently.
            (
                r"([어아여해내둬줘워려셔켜쳐져봐와돼가춰서펴러나타사겨뤄꿔]야(?:만)?)"
                r"(?:(한다 +(?:는|며|고|면)|한 +다)(?![가-힣])|"
                r"(?=하(?:는|며|지|고|면|겠|나|기|다|도록|니|지만)|한다|할|합니|했|해(?:요|도|서)?(?![가-힣])|될|됩니|된[다고]))"
            ),
            lambda m: m[1] + " " + (m[2] or "").replace(" ", ""),
            "의무를 나타내는 보조 용언을 띄어 씁니다.",
        ),
        (
            "particle-spacing",
            r"(?<!\w)(순서|마음|규칙|방법|예정|뜻|계획|약속|말|설명|예상) +(대로|만큼)(?![가-힣])",
            lambda m: m[1] + m[2],
            "명사 뒤의 조사 ‘대로’와 ‘만큼’을 붙여 씁니다.",
        ),
        (
            "bound-noun",
            r"(?<=[가-힣])(한|운|은|는|할|될|을|볼|줄|진|했을)(대로|만큼|뿐|것)(?=(?:이|을|은|과|의|이다|이다가|이다만|이라|일|이므로|입니다|이죠|인|인가|만|만이|만큼|만으로)?(?!\w))",
            lambda m: (
                None
                if re.search(r"(?:무한|최소한|권한|역할|엔진|재산|되는)$", m.string[: m.start(2)])
                else m[1] + " " + m[2]
            ),
            "관형어 뒤 의존 명사를 띄어 씁니다.",
        ),
        (
            "purpose",
            PURPOSE_DE.pattern,
            lambda m: "는 데",
            "용도나 대상인 일을 가리키는 ‘데’를 띄어 씁니다.",
        ),
        (
            "question",
            r"([가-힣](?:는|할|될|인|울|릴|을|일|볼|갈|올|날|질|줄|설|낼|킬|둘|랄|실)) +지(?=(?:를|는|도)? +(?:알|파악|결정|확인|모르|몰|설명|궁금|보여|보이|판단|생각|고민|나타|예측|선택|검사|이해|살펴|물어|정의|기억|매우 궁금))",
            lambda m: m[1] + "지",
            "간접 의문을 나타내는 어미를 붙여 씁니다.",
        ),
        (
            "ongoing",
            r"(?<!\w)(실행|사용|개발|분석|진행|작성|처리|실험|구현|동작|테스트|작업|검토|검사|설치|수행|전송|수정|변환|작동|측정|계산|출력|대기|이동|저장|읽는|공부|인쇄|활동|검증|회의|운전|통화|근무)중(?=(?:인|이다|이|에|에는|에도|이라면|인지는|일|이었다|으로|이던|이고|입니다|인지를|이며|이므로|이었|이어서|이지만|일지라도)?(?!\w))",
            lambda m: m[1] + " 중",
            "일이 진행되는 동안을 나타내는 ‘중’을 띄어 씁니다.",
        ),
        (
            "prohibition",
            r"(?:면|서는|해선) 안(?=되|돼|됩|된|될)",
            lambda m: m[0] + " ",
            "금지하는 뜻의 ‘안 되다’를 확인하세요.",
        ),
        (
            "quantity",
            r"(?<!\w)(한|두|세|네|몇|여러|다섯|여섯|일곱|여덟|아홉|열)(가지|권|명|마리|줄|개월|시간|단계|종류|자리|개|달|번|장|차례)(?=(?:을|를|은|는|이|가|로|의|에도|씩|과|와|만|에서|이다|다|인지|까지|부터|밖에)?(?!\w))",
            lambda m: (
                None
                if m[0] in {"한번", "한자리"}
                or m[0] == "한가지"
                and re.match(r"(?:로|다|이다|처럼|같이)", m.string[m.end() :])
                else m[1] + " " + m[2]
            ),
            "수량과 단위를 구분하세요.",
        ),
    ]:
        checker.add_rule(
            matchum.RegexRule(
                "ko." + key,
                pattern,
                replacement,
                message,
                category=matchum.Category.SPACING,
            )
        )
    return checker


def _exception(c, text):
    """Context guards for upstream patterns with common alternative parses."""
    left, right = text[max(0, c.start - 24) : c.start], text[c.end : c.end + 20]
    if c.rule_id == "spacing.018" and left.endswith("마") and right.startswith(("았", "는")):
        return True
    if c.rule_id == "ctx.005":
        return not re.match(r" +(?:그랬|그런|그러|한 |했|하[는지]|늦|피했)", right)
    if c.rule_id == "ending.008":
        return bool(re.search(r"지(?:는|도|만)? $", left))
    if c.rule_id == "doe.012" and c.original == "않되":
        return bool(NEGATIVE_LINK.search(left) and not re.match("[가-힣]", right))
    if c.rule_id == "doe.120":
        # Honorific reported speech after a verb stem, e.g. 웃으시대요.
        return bool(
            left
            and KO_TOKEN.fullmatch(left[-1])
            and matchum.jongseong(left[-1])
            and re.match(r"(?:요)?(?![가-힣])", right)
        )
    if c.rule_id in {"ctx.004", "adv.064"}:
        return bool(re.match("[가-힣]", right))
    if c.rule_id == "adv.115":
        return bool(re.search("[가-힣][을를] $", left))
    if c.rule_id == "spacing.015" and c.original == "밀리가" and left.endswith("패"):
        return True
    if c.rule_id == "ending.001":
        return c.original in {"들께", "님께", "분께", "생께", "모께"}
    if c.rule_id == "spacing.015":
        return c.original in {"일리가", "블리가"} and not left.endswith("것")
    if c.rule_id == "spacing.001":
        return (
            c.original.startswith("별수")
            or c.original.endswith("수없")
            and right.startswith("이")
            or c.original.startswith("실수 ")
            and not re.search("[가-힣]$", left)
        )
    if c.rule_id == "spacing.008" and c.original.startswith("수 "):
        return left.endswith(("함", "변", "계", "상", "정", "실", "허", "점", "지", "분", "소"))
    if c.rule_id == "spacing.009":
        return c.original in {"날수도", "일수도", "몰수도", "실수도"} and not re.search("[가-힣]$", left)
    if c.rule_id == "adv.032":
        return left.endswith("몇")
    if c.rule_id == "doe.045":
        return left.endswith("모")
    if c.rule_id == "doe.086":
        return right.startswith("스")
    if c.rule_id == "spacing.003":
        return right.startswith("문") or c.original == "골때" and right.startswith("리")
    if c.rule_id.startswith(("loan.", "noun.")):
        return bool(
            right
            and re.match("[가-힣]", right)
            and not re.match(
                r"(?:이|가|의|에|로|으로|을|를|과|와|은|는|도|만|들|부터|까지|처럼|보다|에서|이다|입니다)(?![가-힣])",
                right,
            )
        )
    return False


class KoreanChecker:
    """Find Korean spelling, spacing, particle and OCR issues."""

    def __init__(self, *, nouns=(), ignore=()):
        ignore = tuple(ignore)
        self.ignore = {word.casefold() for word in ignore}
        self.ko = korean_checker(nouns, ignore)

    @staticmethod
    def document_vocabulary(blocks):
        """Count only this document, without storing its paragraphs."""
        vocab = Vocabulary()
        for text in blocks:
            vocab.add_text(text)
        return vocab

    def find_boundary(self, left, right, *, vocabulary=None, interrupted=False):
        """A paragraph-spanning hit is a review request, never permission to remove markup."""
        if not left or not right:
            return []
        a, b = left.rsplit(" ", 1)[-1], right.split(" ", 1)[0]
        joined = a + "¶" + b
        if any(c in joined for c in ("://", "@", "\x60")) or "¶" in left[-len(a) :] or "¶" in b:
            return []
        if (x := re.search("[가-힣]+$", a)) and (y := KO_TOKEN.match(b)):
            if x[0] == "미" and re.match(r"국도 +[0-9]", right):
                return []
            if (
                interrupted
                and POSTPOSITION.fullmatch(y[0])
                and not predicate_gap(x[0], y[0])
                and x[0] != "때문"
            ):
                return []
            continuation = (
                len(left) > len(x[0]) + 3
                and len(right) > len(y[0])
                and not right.startswith(("이 ", "가 ", "와 "))
            )
            after = None if interrupted else _context_join(left[: -len(x[0])][-16:], x[0], y[0])
            after = after or korean_join(x[0], y[0], vocabulary, at_break=continuation)
            if (
                after
                and y[0] in {"들은", "들을"}
                and independent_in_context("", x[0], y[0], right[len(y[0]) :])
            ):
                return []
            if y[0] == "는데" and not interrupted:
                after = _restore_de(after, right[len(y[0]) :])
            if not after and not interrupted:
                after = prose_boundary(
                    left, right, x[0], y[0], vocabulary, known_noun=bool(BARE_NOUN.fullmatch(x[0]))
                )
            rule = "ko.continuation" if after and " " in after else "ko.boundary"
            if after and after not in self.ignore and x[0] + "¶" + y[0] not in self.ignore:
                return [
                    _finding(
                        left + "¶" + right,
                        len(left) - len(x[0]),
                        len(left) + 1 + len(y[0]),
                        after,
                        rule,
                        "문단 경계에서 문장이 끊겼는지 확인하세요."
                        if rule == "ko.continuation"
                        else "문단 경계에서 단어가 끊겼는지 확인하세요.",
                    )
                ]
        return []

    def find(self, text, *, vocabulary=None):
        """Return suggestions at one-based character offsets into the input."""
        visible = text
        for pattern in (PROTECTED, EXAMPLE):
            visible = pattern.sub(lambda m: "\ufffc" * len(m[0]), visible)
        hits = []
        if KO_TOKEN.search(visible):
            for m in PUNCT_GAP.finditer(visible):
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        m[0] + " ",
                        "ko.punctuation",
                        "문장 부호 뒤에 공백이 필요한지 확인하세요.",
                    )
                )
            for m in re.finditer(
                r"(?<!\w)(오류|클릭|결함|수익|생산|증가|완료|해결|달성|응답|실패|손실|이혼|비트|선택|발생|이용|백분|성공|확|출석|합격|효|점유|가동|회전|사용)(율|률)(?=$|[^가-힣]|은|이|을|과|도|만|로|의|에)",
                visible,
            ):
                final = matchum.jongseong(m[1][-1])
                suffix = "율" if not final or final == "ㄴ" else "률"
                if m[2] != suffix and m[0] not in self.ignore:
                    hits.append(
                        _finding(
                            text,
                            m.start(),
                            m.end(),
                            m[1] + suffix,
                            "ko.rate",
                            "모음과 ㄴ 받침 뒤에서는 ‘율’을 씁니다.",
                        )
                    )
            for m in re.finditer(
                r"(?<![가-힣])(제|고|감|편|불|미|창) +안(?=하(?:게|는|고|면|지|다|여|기)|한(?:다|다는|다면)|할(?:지| |$)|했|해(?:야|서)|합니)",
                visible,
            ):
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        m[1] + "안",
                        "ko.split-verb",
                        "앞 음절과 합쳐 한 단어를 이루는지 확인하세요.",
                    )
                )
            for m in re.finditer(r"[가-힣]때문(?=에|이|일|도|만|으로|$)", visible):
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        m[0][0] + " 때문",
                        "ko.cause",
                        "원인을 나타내는 ‘때문’을 띄어 씁니다.",
                    )
                )
            previous = None
            for m in KO_TOKEN.finditer(visible):
                if previous and visible[previous.end() : m.start()] == " ":
                    before_pair = visible[max(0, previous.start() - 16) : previous.start()]
                    after = _context_join(before_pair, previous[0], m[0]) or korean_join(
                        previous[0], m[0], vocabulary
                    )
                    # An object before the quantity distinguishes '하나 가진다'
                    # from a statement about which side loses ('하나가 진다').
                    if (
                        previous[0] == "가"
                        and m[0] == "진다"
                        and re.search("[을를] 하나 $", before_pair)
                    ):
                        after = "가진다"
                    right = visible[m.end() : m.end() + 48]
                    if not after and detached_ending(previous[0], m[0], right):
                        after = previous[0] + m[0]
                    if m[0] == "는데":
                        after = _restore_de(after, right)
                    if (
                        after
                        and after not in self.ignore
                        and visible[previous.start() : m.end()] not in self.ignore
                        and not independent_in_context(before_pair, previous[0], m[0], right)
                        and not next_word_stronger(m[0], right, vocabulary)
                    ):
                        hits.append(
                            _finding(
                                text,
                                previous.start(),
                                m.end(),
                                after,
                                "ko.word-break",
                                "단어 중간에 공백이 들어갔는지 확인하세요.",
                            )
                        )
                previous = m
            for c in self.ko.find(visible):
                if (
                    "\ufffc" not in c.original
                    and c.original.casefold() not in self.ignore
                    and not _exception(c, visible)
                ):
                    hits.append(_finding(text, c.start, c.end, c.suggestion, c.rule_id, c.message))
        # Do not expose overlapping edits after adding context for a leading space.
        ordered = sorted(hits, key=lambda hit: hit["offset"])
        non_overlapping = []
        end = 0
        for hit in ordered:
            if (
                hit["offset"] >= end
                and hit["before"] != hit["after"]
                and hit["before"].casefold() not in self.ignore
            ):
                non_overlapping.append(hit)
                end = hit["offset"] + len(hit["before"])
        return non_overlapping
