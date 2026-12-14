"""Opt-in offline English proofreading for plain text and adjacent paragraphs."""

from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache

from spellchecker import SpellChecker

from .common import EXAMPLE, PROTECTED, _finding

IDENTIFIER = re.compile(r"(?:GETFIELD|PUTFIELD|class|def|function|struct|식별자)\s+$")
# Text extracted from technical documents can contain unmarked code.
# Require syntax at the token itself, not merely a technical topic nearby.
CODE_TAIL = re.compile(
    r"\.(?:c|cc|cpp|h|hpp|o|s|java|class|js|ts|py|rs|sh|txt|json|xml|html|md)(?![a-zA-Z0-9_])"
    r"|\.[A-Za-z_]\w*\(|(?:->|::)[a-zA-Z_]"
    r"|\s*(?:==|!=|:=|=>)|\s+in\s+\{|\[[a-zA-Z_]\w*\]"
    r"|\.[A-Za-z_]\w*\]"
)
EN_WORD = re.compile(r"(?<![\w'’])([A-Za-z]{3,32})(?![\w'’])")
MODAL = re.compile(
    r"\b(?:should|might|could|would|must) (of)(?= (?:been|gone|done|seen|known|made|taken)\b)",
    re.IGNORECASE,
)
OCR_PAIRS = (
    ("rn", "m"),
    ("in", "m"),
    ("li", "h"),
    ("cl", "d"),
    ("vv", "w"),
    ("t", "f"),
)
COMMON = {
    "adress": "address",
    "recieve": "receive",
    "speling": "spelling",
    "teh": "the",
    "adn": "and",
    "wierd": "weird",
}


REPEAT = re.compile(r"\b(the|are|of|to|with|from|for|into|this|in|on|an) +\1\b", re.IGNORECASE)
ARTICLE = re.compile(
    r"\b(?:[aA] (?:algorithm|integer|important|instance|object|expression|array|example|error|"
    r"operation|element|event|address|application|argument|alternative|input|output|edge|"
    r"equation|interesting|article|apple|orange|unusual|hour|honest|empty|open|option|interface|"
    r"image|idea|exception|answer|email|undefined|attribute|identifier|engine|"
    r"engineer|artist|elephant|editor|electrician|officer|epiphany|interactive|excellent|"
    r"unhurried|unexpected|independent|alarming|ideal|instruction|expected|exact|angle|"
    r"API|HTML|MRI|MBA|XML|FBI|SDK|FSM|RBM)|"
    r"[aA]n (?:variable|function|node|table|pointer|computer|processor|program|problem|class|"
    r"system|method|different|large|small|single|simple|message|pair|tree|file|model|binary|"
    r"number|unique|user|unit|useful|university|one|European|union|uniform|universal|"
    r"USB|CPU|GPU|UFO|PDF))\b"
)
# In extracted diagrams a and b can be paired labels. Match the same noun
# on both labels and require address-like numbers, not merely a nearby b.
ADDRESS_LABEL = re.compile(r"\d+ +$")
SYMBOL = re.compile(r"\((?:cons|list|append|vector) *['’]$|\(['’]$")
SENTENCE_START = re.compile(r"""(?:\A|[.!?](?=[ \t])|\n)[ \t‘“"']*$""")
BAD_EXAMPLE = re.compile(r"[.!?]?[’”'\"]?(?:은|는|이|가)? *(?:올바른 문법이 아니|틀린 문장|잘못된 표현)")


def article_context(text, match, article, word):
    """Distinguish an article from a symbol, diagram label or grammar example."""
    left = text[max(0, match.start() - 48) : match.start()]
    right = text[match.end() : match.end() + 64]
    if right.startswith((" Monad ", " where")) or BAD_EXAMPLE.match(right):
        return False
    if article == "A" and not SENTENCE_START.search(text, max(0, match.start() - 48), match.start()):
        return False
    if article == "A" and re.search(r"\bB " + word + r"\b", right):
        return False
    # A lost initial letter can also turn "a tangle of ..." into "a angle of ...".
    if word == "angle" and re.match(r" of (?![0-9])", right):
        return False
    if article == "a":
        if SYMBOL.search(left):
            return False
        if word == "instruction" and re.search(r"\b(?:the|1) $", left):
            return False
        if ADDRESS_LABEL.search(left) and re.match(r"(?: +\d+){1,4} +b +" + word + r"\b", right):
            return False
    return True


DEMO = re.compile(
    r"\b(?:regex|regexp|repeated words?|duplicate words?|the the springtime|of of text|"
    r"are are repeated|literal string)\b|중복(?:된)? 단어|반복되는 단어",
    re.IGNORECASE,
)


def _repeat_context(text, match):
    """Distinguish quoted examples, lists of values and damaged layout from plain typos."""
    left = text[max(0, match.start() - 48) : match.start()]
    right = text[match.end() : match.end() + 48]
    if left.endswith(("'", '"', "‘", "“")) and re.match(
        r"""['"’”][^.!?\n]{0,40}(?:중복|반복)(?:되는|된)? 단어""", right
    ):
        return "example"
    if re.search(
        r"""\b(?:(?:actually|literally) saying|means|literally|translates to)[, :]+['"‘“]$""",
        left,
        re.IGNORECASE,
    ) and re.match(r"""(?: [\w-]+){0,3}[,.]?['"’”]""", right):
        return "example"
    word = match[1].lower()
    if re.match(r", *" + word + r"\b", right, re.IGNORECASE) and re.search(
        r"\b(?:stack|registers?|operands?)\b|스택|레지스터|피연산자", left, re.IGNORECASE
    ):
        return "example"
    if (
        right.startswith(("-", "‐"))
        or left.endswith("[")
        and "]" in right
        or re.search(r"\bfrom +$", left, re.IGNORECASE)
        and word == "to"
        or word in {"of", "in"}
        and re.match(r" +(?:is|was|were|with)\b", right, re.IGNORECASE)
        or re.search(r"\b[A-Z]{2,} +$", left)
        and match[1].isupper()
    ):
        return "review"
    return "edit"


TECHNICAL = frozenset(
    {
        "inode",
        "typedef",
        "umask",
        "vfork",
        "pthread",
        "fclose",
        "queueing",
        "ebook",
        "intro",
        "attaches",
        "wikimedia",
        "automagically",
        "recommender",
        "refactoring",
        "ftplugin",
        "perceptrons",
        "bytecode",
        "filesystem",
        "keymap",
        "filetype",
        "callback",
        "subroutine",
        "debugger",
        "compiler",
        "namespace",
        "iterator",
        "boolean",
        "middleware",
    }
)
# Context takes precedence over the dictionary's most frequent neighbor.
EN_CONTEXT = (
    (re.compile(r"\b(?:bultd fa[il]led|build falled)\b"), "build failed"),
    (re.compile(r"(?<=United )itates\b"), "States"),
    (
        re.compile(
            r"\bserise(?= of (?:scale|humor|humour|direction|purpose|duty|belonging|security)\b)"
        ),
        "sense",
    ),
    (re.compile(r"\bcharige(?= the (?:subject|topic)\b)"), "change"),
    (re.compile(r"\bassump +tion\b"), "assumption"),
    (
        re.compile(r"\bs?equential gradient descen\b"),
        "sequential gradient descent",
    ),
)
# A spell-only candidate such as "inconsistent" can reverse the meaning
# when "is" was joined to an adjective. Require evidence on both sides.
PREDICATE_SUBJECT = re.compile(
    r"\b(?:it|this|that|the [a-z]+|an? [a-z]+|(?:our|your|each|this|that) [a-z]+) +$",
    re.IGNORECASE,
)
FUSED_PREDICATE = re.compile(
    r"is(consistent|correct|complete|possible|valid|available|visible|empty|equal|different|"
    r"ready|true|false|required|important|necessary|unknown|defined|unique|positive|negative)"
    r"(?=[,;?!]|\.(?!\w)| +(?:but|and|or|with|if|when|for|to|from|in|on|by|because|as)\b|$)"
)
# "Lotted" is valid in auctions. A missing initial b is plausible in
# "blotted out" with an object that can be obscured or erased.
BLOT_OBJECT = r"\b(?:sun|moon|stars?|sky|light|view|names?|memories|memory|debts?|sins?)\b"
BLOT_ACTIVE = re.compile(r" +out +(?:the +)?" + BLOT_OBJECT, re.IGNORECASE)
BLOT_PASSIVE = re.compile(
    BLOT_OBJECT + r"(?: +(?:from|of|in)(?: +[a-z'’]+){1,8})?"
    r" +(?:is|are|was|were|been) +(?:[a-z]+ly +)?$",
    re.IGNORECASE,
)


def context_repair(token, left, right):
    if token == "lotted" and (
        BLOT_ACTIVE.match(right) or re.match(r" +out\b", right) and BLOT_PASSIVE.search(left)
    ):
        return "blotted"
    if (
        (m := FUSED_PREDICATE.match(token + right))
        and len(m[0]) == len(token)
        and PREDICATE_SUBJECT.search(left)
    ):
        return "is " + m[1]
    if token == "thereb" and left.endswith(", ") and re.match(r" +[a-z]{3,}ing\b", right):
        return "thereby"
    if (
        token == "havea"
        and re.search(r"\b(?:(?:do|does|did)n['’]t|not) +$", left)
        and re.match(r" +[b-df-hj-np-tv-z][a-z]{2,}\b", right)
    ):
        return "have a"
    return None


LATIN = re.compile(r"\bin +loco +parentis\b", re.IGNORECASE)
OCR_PATTERN = re.compile(r"rn|in|li|cl|vv|[tflm]")
CONFUSIONS = dict(OCR_PAIRS, m="n", l="i", f="t")


def _words(text):
    return frozenset(text.split())


HYPHEN_PREFIXES = _words(
    "non re un anti self well co pre inter sub cross in post semi over under out mid long full multi"
)


HYPHEN = re.compile(r"(?<![\w'-])([A-Za-z]{2,24})-[ ¶]([a-z]{2,24})(?![\w'-])")
LABEL = r"(?P<label>[A-Z]{2,32}(?:-[A-Z]{2,32})*(?: [A-Z]{2,32}){0,4})"
MARGIN_LABEL = re.compile(r"(?<=[a-z] )" + LABEL + r"(?= [A-Z]?[a-z])")
SPLIT_LABEL = re.compile(r"\b([A-Za-z]{2,24})- " + LABEL + r" ([a-z]{2,24})\b")
CONTROL = re.compile(
    r"\b(?:press|hit|click|type|use|select|choose|enter|hold|tap|key|button|command|"
    r"set|named|called|labelled|labeled|write|spell|keyword|run) $",
    re.IGNORECASE,
)


def _echoed_label(text, match):
    """Look for an ordinary lowercase occurrence nearby, within this paragraph."""
    label = match["label"].lower()
    left = text[max(0, match.start() - 180) : match.start()].rsplit("\n", 1)[-1]
    right = text[match.end() : match.end() + 180].split("\n", 1)[0]
    if len(label) < 5 or CONTROL.search(left) or right.startswith((" button", " key", " command")):
        return False
    return any(
        label in side and re.search(r"\b" + re.escape(label) + r"s?\b", side) for side in (left, right)
    )


def _visible(text):
    for pattern in (PROTECTED, EXAMPLE):
        text = pattern.sub(lambda m: "\ufffc" * len(m[0]), text)
    return text


def english_join(left, right, dictionary, vocabulary):
    """Join a possible line break only with evidence for the combined word."""
    word = (left + right).lower()
    if left.isupper() or len(word) < 5 or left.lower() == "ex" and word not in dictionary:
        return None
    hyphen = left.lower() + "-" + right
    if hyphen in dictionary or (isinstance(vocabulary, Vocabulary) and vocabulary.hyphens[hyphen]):
        return None
    if word not in dictionary and not (vocabulary and vocabulary[word] >= 2):
        return None
    if left.lower() in HYPHEN_PREFIXES and right in dictionary:
        return None
    return left + right


class Vocabulary(Counter):
    """Keep word counts and attested hyphenated spellings for one document."""

    def __init__(self):
        super().__init__()
        self.hyphens = Counter()
        self.margin_phrases = set()

    def add_text(self, text):
        """Index a paragraph without crossing its boundary."""
        self.update(m[0].lower() for m in EN_WORD.finditer(text))
        if "-" in text:
            self.hyphens.update(w.lower() for w in re.findall(r"\b[a-zA-Z]+-[a-zA-Z]+\b", text))
        # Several distinct multiword echoes are better evidence of page layout
        # than repeated occurrences of one acronym or a command name.
        if len(self.margin_phrases) < 3 and MARGIN_LABEL.search(text):
            visible = _visible(text)
            for m in MARGIN_LABEL.finditer(visible):
                if " " in m["label"] and _echoed_label(visible, m):
                    self.margin_phrases.add(m["label"])
                    if len(self.margin_phrases) == 3:
                        break


LINK = frozenset(
    "the an of and by or as than in into for from to a is be that which each every its this these those with on at can may will would must might have their our your".split()  # noqa: SIM905
)
# An article followed directly by another function word can indicate a
# missing inline formula or a column break, not a simple line wrap.
AFTER_ARTICLE = frozenset(
    "a an the in into at of and by or than to with from for on be is their our your this these those".split()  # noqa: SIM905
)
PROSE_END = re.compile(r"(?:[a-z]+ ){2,}[a-z]+$")
PROSE_START = re.compile(r"^[a-z]+ [a-z]+ [a-z]+")
FLOW_END = re.compile(r"(?:[a-z]+ ){3,}[a-z]+$")
FLOW_START = re.compile(r"^[a-z]+(?:[-,]? [a-z]+){2,}")


class EnglishChecker:
    """Check English prose using dictionary counts and contextual evidence."""

    def __init__(self, *, ignore=()):
        self.ignore = {word.casefold() for word in ignore}
        self.en = SpellChecker(distance=1)
        self.ocr_choices = lru_cache(maxsize=32768)(self._ocr_choices)
        self.suggest = lru_cache(maxsize=32768)(self._suggest)

    def _suggest(self, word):
        # Real words stay unchanged. Some OCR confusions cost two edits, so
        # evaluate those explicitly instead of enabling fuzzy distance two.
        if word in self.en or word in self.ignore or word in TECHNICAL:
            return None
        if word in COMMON and COMMON[word] in self.en:
            return COMMON[word]
        if len(word) < 5 or word in {
            "stdin",
            "stdout",
            "stderr",
            "multi",
            "modulo",
            "endian",
            "minimax",
            "perceptron",
            "callee",
            "qsort",
            "significand",
            "posteriori",
            "youre",
            "clojure",
        }:
            return None
        variants = set()
        for source, target in OCR_PAIRS:
            for m in re.finditer(source, word):
                variant = word[: m.start()] + target + word[m.end() :]
                if variant in self.en:
                    variants.add(variant)
        choices = variants.union(self.en.candidates(word) or ())
        if not choices:
            return None
        ranked = sorted(choices, key=lambda s: (-self.en[s], s))
        best = ranked[0]
        if word.endswith(("ised", "isation", "ising", "our", "ours")) and best == word.replace(
            "is", "iz"
        ).replace("our", "or"):
            return None
        if word == best + "s" or (word.endswith("s") and word[:-1] in self.en):
            return None
        if variants and best not in variants:
            return None
        if self.en[best] <= 50 or len(ranked) > 1 and self.en[best] < 20 * self.en[ranked[1]]:
            return None
        return best

    @staticmethod
    def document_vocabulary(blocks):
        """Count only this document, without storing its paragraphs."""
        vocab = Vocabulary()
        for text in blocks:
            vocab.add_text(text)
        return vocab

    def _ocr_choices(self, word):
        if (
            len(word) < 5
            or word
            in {
                "tather",
                "tacing",
                "turies",
                "tractions",
                "monsense",
                "strate",
                "scart",
                "nullities",
                "fracking",
                "interiority",
                "tully",
                "scheines",
                "horning",
                "modding",
                "clift",
                "taked",
                "leaming",
                "versity",
                "gafter",
                "fangled",
                "martinl",
                "tearned",
                "tritter",
            }
            or word in self.en
            or word in TECHNICAL
            or word in self.ignore
        ):
            return ()
        result = set()
        for m in OCR_PATTERN.finditer(word):
            choice = word[: m.start()] + CONFUSIONS[m[0]] + word[m.end() :]
            if choice in TECHNICAL or self.en[choice] >= 50:
                result.add(choice)
        return tuple(sorted(result))

    def _ocr(self, token, context, vocabulary):
        word = token.lower()
        if word in self.ignore:
            return None
        if context.endswith("Morgan ") and token == "Kautmann":
            return "Kaufmann"
        if word == "leaming" and vocabulary and vocabulary["learning"] >= 3:
            return "Learning" if token.istitle() else "learning"
        if (
            word.endswith("in")
            and self.en[word + "g"]
            and not re.search(
                r"\b(?:would|could|might|may|should|does|did|to) $", context, flags=re.IGNORECASE
            )
        ):
            # A missing final g competes with a scan of m as in.
            return None
        choices = self.ocr_choices(word)
        # Resolve ambiguous scans using a dominant spelling in this document
        # (e.g. butfer can come from either buffer or butter).
        if choices and vocabulary:
            supported = [candidate for candidate in choices if vocabulary[candidate]]
            if len(supported) == 1:
                best = supported[0]
                # A common name and a real system identifier can each be
                # one edit away from a more frequent word. Prefer digraphs
                # or a vertical-stroke confusion over a generic substitution.
                characteristic = (
                    len(choices) > 1
                    and len(word) >= 6
                    or len(word) > len(best)
                    and not word.startswith("in")
                    and (token.islower() or word[0] == best[0])
                    or "l" in word
                    and word.replace("l", "i", 1) == best
                    or word.count("m") > 1
                    and word.count("m") > best.count("m")
                )
                if characteristic and vocabulary[best] >= max(3, 5 * vocabulary[word]):
                    return best.capitalize() if token.istitle() else best
        if len(choices) != 1:
            return None
        best = choices[0]
        # A doubled t can also be a misread rt. Keep the original f/t
        # reading unless the document actually supports the competing word.
        if vocabulary and "tt" in word and "ft" in best:
            alternative = word.replace("tt", "rt", 1)
            if (
                best == word.replace("tt", "ft", 1)
                and alternative in self.en
                and vocabulary[alternative]
            ):
                if vocabulary[alternative] >= max(5, 5 * vocabulary[word], 3 * vocabulary[best]):
                    return alternative.capitalize() if token.istitle() else alternative
                if vocabulary[best] < 3 * vocabulary[alternative]:
                    return None
        if (
            best not in TECHNICAL
            and not (word.startswith("l") and best.startswith("i") and context.endswith(" "))
            and not (
                "t" in word
                and any(
                    word[: m.start()] + "f" + word[m.end() :] == best for m in re.finditer("t", word)
                )
            )
            and not (len(word) >= 7 and self.en[best] >= 1000)
        ):
            return None
        if len(word) < 6 and not (vocabulary and vocabulary[best] >= 2) and self.en[best] < 3000:
            return None
        if (
            token.istitle()
            and self.en[best] < 100
            and best not in TECHNICAL
            and not (vocabulary and vocabulary[best])
        ):
            return None
        return best.capitalize() if token.istitle() else best

    def find_boundary(self, left, right, *, vocabulary=None, interrupted=False):
        """A paragraph-spanning hit is a review request, never permission to remove markup."""
        if not left or not right:
            return []
        a, b = left.rsplit(" ", 1)[-1], right.split(" ", 1)[0]
        joined = a + "¶" + b
        if any(c in joined for c in ("://", "@", "\x60")) or "¶" in left[-len(a) :] or "¶" in b:
            return []
        if (
            not interrupted
            and a in self.en
            and b in self.en
            and a != b
            and not (a in {"the", "a", "an"} and b in AFTER_ARTICLE)
            and len(left) >= 32
            and (
                (a in LINK or b in LINK)
                and len(right) >= 24
                and PROSE_END.search(left[-80:])
                and PROSE_START.match(right)
                or len(right) >= 18
                and (len(a) > 1 or a == "a")
                and (len(b) > 1 or b == "a")
                and FLOW_END.search(left[-80:])
                and FLOW_START.match(right)
                and re.search(r"[a-z][.!?](?: |$)", right[:300])
            )
            and a not in self.ignore
            and b not in self.ignore
            and joined not in self.ignore
        ):
            return [
                _finding(
                    left + "¶" + right,
                    len(left) - len(a),
                    len(left) + 1 + len(b),
                    a + " " + b,
                    "en.continuation",
                    "Check whether this sentence continues across a paragraph break.",
                )
            ]
        # A double dash in typeset prose may precede the split word. Keep
        # ordinary hyphenated compounds and command-line options protected.
        start = a.rfind("--") + 2 if re.search(r"[a-zA-Z]--[a-zA-Z]+-$", a) else 0
        if a.endswith("-") and (m := HYPHEN.search(joined[start:])):
            after = english_join(m[1], m[2], self.en, vocabulary)
            if after and after.lower() not in self.ignore and m[0].lower() not in self.ignore:
                base = len(left) - len(a) + start
                return [
                    _finding(
                        left + "¶" + right,
                        base + m.start(),
                        base + m.end(),
                        after,
                        "en.boundary",
                        "Check the end-of-line hyphen across paragraphs.",
                    )
                ]
        return []

    def _supported(self, word, candidate, vocabulary):
        if not vocabulary or word in COMMON:
            return True
        # Sparse texts provide little independent evidence. For larger ones
        # prefer an attested word, even for an OCR error repeated by a scanner.
        seen, proposed = vocabulary[word], vocabulary[candidate]
        if proposed >= max(2, 4 * seen):
            return True
        if seen >= 3:
            return False
        return len(vocabulary) < 100 or proposed >= 2

    def find(self, text, *, vocabulary=None):
        """Return suggestions at one-based character offsets into the input."""
        visible = _visible(text)
        hits = []
        # Layout can only be confirmed against the page. Never propose deleting a label.
        for pattern in (SPLIT_LABEL, MARGIN_LABEL):
            if pattern is MARGIN_LABEL and not (
                isinstance(vocabulary, Vocabulary) and len(vocabulary.margin_phrases) >= 3
            ):
                continue
            for m in pattern.finditer(visible):
                if pattern is SPLIT_LABEL:
                    if not english_join(m[1], m[3], self.en, vocabulary):
                        continue
                elif not _echoed_label(visible, m):
                    continue
                start, end = m.span("label")
                hit = _finding(
                    text,
                    start,
                    end,
                    m["label"],
                    "en.margin",
                    "Check whether a margin label interrupted the text.",
                )
                hits.append(dict(hit, review_only=True))
        for m in re.finditer(
            r"\ba edge(?= against (?:death|inflation|risk|loss|uncertainty)\b)",
            visible,
        ):
            if "edge" not in self.ignore:
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        "a hedge",
                        "en.collocation",
                        "Check for a lost initial letter after the article.",
                    )
                )
        for m in REPEAT.finditer(visible):
            window = visible[max(0, m.start() - 66) : m.end() + 66]
            if (
                m[1].lower() not in self.ignore
                and not DEMO.search(window)
                and not m[0].isupper()
                and m[0].split()[1].islower()
            ):
                kind = _repeat_context(visible, m)
                if kind == "example":
                    continue
                hit = _finding(
                    text,
                    m.start(),
                    m.end(),
                    m[0] if kind == "review" else m[1],
                    "en.repeat",
                    "Check for a repeated word or interleaved columns.",
                )
                if kind == "review":
                    hit["review_only"] = True
                hits.append(hit)
        for m in ARTICLE.finditer(visible):
            article, word = m[0].split()
            if word.lower() in self.ignore or not article_context(visible, m, article, word):
                continue
            fixed = article[0] + ("n" if len(article) == 1 else "")
            hits.append(
                _finding(
                    text,
                    m.start(),
                    m.end(),
                    fixed + " " + word,
                    "en.article",
                    "Check the indefinite article against the following sound.",
                )
            )
        for m in HYPHEN.finditer(visible):
            if "¶" in m[0]:
                continue
            after = english_join(m[1], m[2], self.en, vocabulary)
            if after and after.lower() not in self.ignore:
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        after,
                        "en.hyphen",
                        "Check the hyphen and space within the word.",
                    )
                )
        for m in MODAL.finditer(visible):
            if "of" not in self.ignore:
                hits.append(
                    _finding(
                        text,
                        m.start(1),
                        m.end(1),
                        "have",
                        "en.modal",
                        "Check for a perfect infinitive after a modal verb.",
                    )
                )
        covered_starts = set()
        for pattern, after in EN_CONTEXT:
            for m in pattern.finditer(visible):
                covered_starts.update(range(m.start(), m.end()))
                if after.casefold() not in self.ignore:
                    hits.append(
                        _finding(
                            text,
                            m.start(),
                            m.end(),
                            after,
                            "en.context",
                            "Check the spelling or spacing in this phrase.",
                        )
                    )
        for m in EN_WORD.finditer(visible):
            if m.start() in covered_starts:
                continue
            token = m[0]
            # A truncated line can look one letter away from another word.
            # Protect it from both OCR and ordinary spelling substitutions.
            if visible[m.end() : m.end() + 1] == "-" and not visible[m.end() + 1 :].strip():
                continue
            if token == "Teh" and re.match(
                r", +[A-Z]\.| +et +al\b| +등(?:[은이도과의]|[ ,(]|$)",
                visible[m.end() :],
            ):
                continue
            if token.lower() == "parentis" and LATIN.search(visible[max(0, m.start() - 16) : m.end()]):
                continue
            if CODE_TAIL.match(visible, m.end()) or IDENTIFIER.search(
                visible[max(0, m.start() - 16) : m.start()]
            ):
                continue
            if token.lower() == "lotted" or token.startswith(("is", "thereb", "havea")):
                if token in self.ignore:
                    continue
                if visible.startswith("(", m.end()):
                    continue
                repair = context_repair(
                    token, visible[max(0, m.start() - 80) : m.start()], visible[m.end() : m.end() + 48]
                )
                if repair:
                    if repair not in self.ignore:
                        hits.append(
                            _finding(
                                text,
                                m.start(),
                                m.end(),
                                repair,
                                "en.context",
                                "Check for a lost space or letter in this phrase.",
                            )
                        )
                    continue
                if token.lower() == "lotted":
                    continue
            if token.islower() or token.istitle():
                fixed = self._ocr(token, visible[max(0, m.start() - 24) : m.start()], vocabulary)
                if fixed:
                    hits.append(
                        _finding(
                            text,
                            m.start(),
                            m.end(),
                            fixed,
                            "en.ocr",
                            "Check for a visually similar character introduced by OCR.",
                        )
                    )
                    continue
            if not token.islower() and not (token.istitle() and token.lower() in COMMON):
                continue
            replacement = self.suggest(token.lower())
            if replacement and self._supported(token.lower(), replacement, vocabulary):
                hits.append(
                    _finding(
                        text,
                        m.start(),
                        m.end(),
                        replacement.capitalize() if token.istitle() else replacement,
                        "en.spelling",
                        "Check the spelling against the dictionary and document vocabulary.",
                    )
                )
        # Do not expose overlapping edits after adding context for a leading space.
        ordered = sorted(hits, key=lambda hit: hit["offset"])
        non_overlapping = []
        end = 0
        for hit in ordered:
            if (
                hit["offset"] >= end
                and (hit.get("review_only") or hit["before"] != hit["after"])
                and hit["before"].casefold() not in self.ignore
            ):
                non_overlapping.append(hit)
                end = hit["offset"] + len(hit["before"])
        return non_overlapping
