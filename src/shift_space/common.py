"""Span construction and protected text shared across scripts."""

import re

PROTECTED = re.compile(
    r"(?:https?://|www\.)\S+|(?<![\w.+-])[\w.+-]+@[\w.-]+|[\x60][^\x60\n]*[\x60]"
    r"|[‘“\"'][^‘’“”\"'\n]{1,80}[’”\"'](?:은|는|이|가|을|를|라고|라는)?"
    r"(?=[^.!?\n]{0,18}(?:틀린|잘못|오자|오기|오타|오류|표기|예시|misspell|typo))",
    re.IGNORECASE,
)
EXAMPLE = re.compile(
    r"(?:틀린 (?:문장|표기|예)|잘못 (?:쓰인|쓴|적은) (?:표현|말|예)|오타 예시)"
    r"[^.!?\n]{0,40}(?:[.!?] +|[:：] *)[^.!?\n]{1,100}"
)


def _finding(text, start, end, after, rule, message):
    # Keep a visible first character when a suggestion starts in whitespace.
    if start and text[start].isspace() and not text[start - 1].isspace():
        start -= 1
        after = text[start] + after
    return {
        "offset": start + 1,
        "before": text[start:end],
        "after": after,
        "rule": rule,
        "message": message,
        "prefix": text[max(0, start - 28) : start],
        "suffix": text[end : end + 28],
    }
