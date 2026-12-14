"""Check switches between writing systems within Korean text."""

from __future__ import annotations

import re
from collections.abc import Mapping

from matchum import jongseong

from .common import EXAMPLE, PROTECTED, _finding
from .english import COMMON

# Do not guess the pronunciation of unknown brand names or of arbitrary acronyms.
READINGS = {
    "AI": "에이아이",
    "API": "에이피아이",
    "CPU": "시피유",
    "GPU": "지피유",
    "UI": "유아이",
    "UX": "유엑스",
    "IT": "아이티",
    "USB": "유에스비",
    "PDF": "피디에프",
    "URL": "유알엘",
    "HTML": "에이치티엠엘",
    "CSS": "씨에스에스",
    "HTTP": "에이치티티피",
    "JSON": "제이슨",
    "XML": "엑스엠엘",
    "SQL": "에스큐엘",
    "SDK": "에스디케이",
    "RAM": "램",
    "VPN": "브이피엔",
    "LLM": "엘엘엠",
    "Python": "파이썬",
    "Java": "자바",
    "Kotlin": "코틀린",
    "Swift": "스위프트",
    "JavaScript": "자바스크립트",
    "TypeScript": "타입스크립트",
    "Node.js": "노드제이에스",
    "GitHub": "깃허브",
    "OpenAI": "오픈에이아이",
    "ChatGPT": "챗지피티",
    "Docker": "도커",
    "Linux": "리눅스",
    "Windows": "윈도우즈",
    "Android": "안드로이드",
    "iOS": "아이오에스",
    "React": "리액트",
    "Rust": "러스트",
    "Excel": "엑셀",
}
TOKEN = r"[a-zA-Z][a-zA-Z0-9]*(?:\.[a-zA-Z][a-zA-Z0-9]*)*"
# Require a whole particle. Avoid consuming the first letter of a Korean noun.
WORD = re.compile(
    rf"(?<![\w./@#-])(?P<word>{TOKEN})(?P<space>[ \t]*)"
    r"(?P<particle>으로|로|은|는|을|를|이|가|과|와|에서|에게|의|에|도|만)"
    r"(?P<modifier>는|도|만|부터|까지)?"
    r"(?P<verb>(?:사용|설치|실행|호출|지원|선택|연결|확인|작성|변환|저장|구현|개발|설정|제공)"
    r"(?:한다|했다|합니다|했습니다|하고|하면|하는|하려면|하세요|하기|합니다만|된다|됩니다|됐다|해요))?(?!\w)"
)
# Only flag a run *after* Hangul. A foreign name followed by a Korean particle
# is common. Require two letters, or a Japanese particle and a Han stem with
# a Korean ending. Leave isolated symbols, separators and annotated readings alone.
SCRIPT_SWITCH = re.compile(
    r"(?<![\w./@#])[가-힣]+(?:[А-Яа-яЁё]{2,}[가-힣]*|[ァ-ヺ][ァ-ヺー]+[가-힣]*"
    r"|[をにでが][一-鿿]+[가-힣]+)(?!\w)"
)
PAIRS = ("을를", "은는", "이가", "과와")
KNOWN_TYPOS = {
    **COMMON,
    "enviroment": "environment",
    "langauge": "language",
    "funtion": "function",
    "developement": "development",
}


def particle_form(particle, reading):
    final = jongseong(reading[-1])
    if particle in {"으로", "로"}:
        return "으로" if final and final != "ㄹ" else "로"
    for pair in PAIRS:
        if particle in pair:
            return pair[0 if final else 1]
    return particle


class MixedChecker:
    """Resolve an English token and its Korean suffix as one reviewable span."""

    def __init__(self, *, readings: Mapping[str, str] | None = None, ignore=()):
        self.readings = READINGS.copy()
        for token, reading in (readings or {}).items():
            if not re.fullmatch(TOKEN, token) or not re.fullmatch("[가-힣]+", reading):
                raise ValueError("Expected a Latin token and a Hangul pronunciation")
            self.readings[token] = reading
        self.ignore = {value.casefold() for value in ignore}

    def find(self, text):
        if not re.search("[가-힣]", text) or not re.search("[a-zA-ZА-Яа-яЁёァ-ヺをにでが]", text):
            return []
        visible = text
        for pattern in PROTECTED, EXAMPLE:
            visible = pattern.sub(lambda m: "\ufffc" * len(m[0]), visible)
        findings = []
        for m in SCRIPT_SWITCH.finditer(visible):
            if m[0].casefold() in self.ignore:
                continue
            # There is no safe transliteration without the original text.
            hit = _finding(
                text,
                m.start(),
                m.end(),
                m[0],
                "mixed.script",
                "한 어절에 여러 문자 체계가 섞였습니다. 원문과 대조하세요.",
            )
            findings.append(dict(hit, review_only=True))
        for m in WORD.finditer(visible):
            token, gap, part, modifier, verb = m.groups()
            if token.casefold() in self.ignore or m[0].casefold() in self.ignore:
                continue
            if modifier and part not in {"에", "에서", "에게", "로", "으로"}:
                continue
            # "API 이 문서", "API 와 보니" need context.
            if gap and part in {"이", "와", "만", "도"} and not verb:
                continue
            reading = self.readings.get(token)
            word = token
            if reading is None:
                if token not in KNOWN_TYPOS:
                    continue
                word = KNOWN_TYPOS[token]
                if word in self.ignore:
                    continue
            particle = particle_form(part, reading) if reading else part
            after = word + particle + (modifier or "") + (" " + verb if verb else "")
            if after == m[0] or after.casefold() in self.ignore:
                continue
            if word != token:
                rule, message = "mixed.spelling", "한글 조사 앞에 붙은 영어 철자를 확인하세요."
            elif particle != part:
                rule, message = "mixed.particle", "영문 표현의 한국어 발음에 맞게 조사를 확인하세요."
            else:
                rule, message = "mixed.spacing", "영문 표현에 조사를 붙이고 뒤의 용언을 띄어 쓰세요."
            findings.append(_finding(text, m.start(), m.end(), after, rule, message))
        return findings
