"""Regression and contrast tests for the optional prose checker."""

import unittest

from shift_space.english import EnglishChecker


class ProseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.check = EnglishChecker()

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

    def test_margin_interrupted_word_requires_evidence_and_no_deletion(self):
        sample = "한영 문서에서 com- ALGORITHM putation and data."
        (hit,) = [h for h in self.check.find(sample) if h["rule"] == "en.margin"]
        self.assertEqual(hit["offset"], sample.index("ALGORITHM") + 1)
        self.assertTrue(hit["review_only"])
        self.assertEqual(hit["before"], "ALGORITHM")
        self.assertEqual(hit["before"], hit["after"])
        for text in ("com- ALGORITHM xyz", "com-\nALGORITHM putation", "`com- ALGORITHM putation`"):
            self.assertFalse(any(h["rule"] == "en.margin" for h in self.check.find(text)))

    def test_margin_echo_needs_independent_phrases_in_same_document(self):
        lines = [
            "We need GRAPH THEORY to discuss graph theory.",
            "The two ZERO-SUM GAME players compete in a zero-sum game.",
            "We draw DATA FLOW diagrams to describe data flow.",
        ]
        sample = "Von MAXIMIN Neumann described the maximin method."

        def labels(text, profile):
            return [
                h["before"]
                for h in self.check.find(text, vocabulary=profile)
                if h["rule"] == "en.margin"
            ]

        vocab = self.check.document_vocabulary(lines)
        self.assertEqual(labels(sample, vocab), ["MAXIMIN"])
        self.assertEqual(labels(lines[1], vocab), ["ZERO-SUM GAME"])
        for blocks in (lines[:2] * 5, [f"`{s}`" for s in lines], [sample] * 10):
            self.assertEqual(labels(sample, self.check.document_vocabulary(blocks)), [])
        for text in (
            "Press ENTER to enter your name.",
            "The ALPHA code is part of the alphabet.",
            "See NOTEBOOK for details.\nThis is a notebook.",
            "This is a heading. GRAPH THEORY Basic graph theory.",
            "We use an API to build an api client.",
        ):
            self.assertEqual(labels(text, vocab), [])
        other = EnglishChecker(ignore=["maximin"])
        self.assertFalse(any(h["rule"] == "en.margin" for h in other.find(sample, vocabulary=vocab)))

    def test_context_before_dictionary_substitution(self):
        self.contrast("The rule isconsistent with the rest.", "The rule is consistent with the rest.")
        self.contrast("It ispossible.", "It is possible.")
        self.contrast("Our data isvalid but incomplete.", "Our data is valid but incomplete.")
        self.contrast("She didn't havea plan.", "She didn't have a plan.")
        self.contrast(
            "We removed a step, thereb saving time.", "We removed a step, thereby saving time."
        )

    def test_missing_initial_in_phrasal_verb(self):
        self.contrast("Clouds lotted out the sun.", "Clouds blotted out the sun.")
        self.contrast("The sky was lotted out.", "The sky was blotted out.")
        self.contrast(
            "Debts from the previous year were finally lotted out.",
            "Debts from the previous year were finally blotted out.",
        )
        for text in (
            "The goods were lotted for auction.",
            "The land was lotted out.",
            "We saw the sun. The lots were lotted out.",
            "The light was lotted together with a desk.",
            "The ball was lofted out of play.",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.check.find(text))
        for word in ("lotted", "blotted"):
            self.assertFalse(EnglishChecker(ignore=[word]).find("Clouds lotted out the sun."))

    def test_context_does_not_split_identifiers_or_negative_adjectives(self):
        for text in (
            "This is inconsistent with the rule.",
            "It is impossible.",
            "def isconsistent(value):",
            "The check \x60isconsistent\x60 returns false.",
            "This isvalid.js",
            "A method isvalid() returns false.",
        ):
            with self.subTest(text=text):
                self.assertFalse(self.check.find(text))
        self.assertFalse(EnglishChecker(ignore=["is consistent"]).find("It isconsistent."))

    def test_plain_text_code_and_filenames(self):
        self.contrast("See speling.py for the speling.", "See speling.py for the spelling.")
        for sample in (
            "speling.o를",
            "speling.foo()",
            "speling == 3",
            "speling in {x, y}",
            "speling->next",
        ):
            with self.subTest(text=sample):
                self.assertEqual(self.check.find(sample), [])
        for sample in ("A speling. Next", "Check speling in prose", "speling.htmlpage", "speling.i.e."):
            with self.subTest(text=sample):
                self.assertEqual(self.check.find(sample)[0]["after"], "spelling")

    def test_english(self):
        for bad, good in [
            ("Teh systern is fast.", "The system is fast."),
            ("I could of done it.", "I could have done it."),
            ("Check the speling and adress.", "Check the spelling and address."),
            ("The enviroment changed.", "The environment changed."),
            ("The pertormance improved.", "The performance improved."),
        ]:
            with self.subTest(bad=bad):
                self.contrast(bad, good)

    def test_article_sound_and_sentence_start(self):
        for old, new in [
            ("A error appeared. A engineer replied.", "An error appeared. An engineer replied."),
            ("a excellent editor and a artist", "an excellent editor and an artist"),
            ("실습에서 a interactive tool을 쓴다.", "실습에서 an interactive tool을 쓴다."),
            ("A USB port and a API key.", "A USB port and an API key."),
            ("Open an PDF with a HTML link.", "Open a PDF with an HTML link."),
            ("I said 'a empty string'.", "I said 'an empty string'."),
            ("Use a angle of 30 degrees.", "Use an angle of 30 degrees."),
            ("We need a instruction set.", "We need an instruction set."),
            ("Give 12 a object.", "Give 12 an object."),
        ]:
            with self.subTest(old=old):
                self.contrast(old, new)
        self.assertEqual(EnglishChecker(ignore=["API"]).find("a API call"), [])

    def test_article_symbols_labels_and_grammar_examples(self):
        for text in (
            "the A input and the B input",
            "A input and B input",
            "a angle of cables",
            "The 1 a instruction",
            "See the a instruction",
            "(cons 'a empty)와 (list 'a empty)",
            "(cons'a empty)",
            "RAM 1024 a object 1025 2048 b object 2049",
            "Is it a elephant?는 올바른 문법이 아니다.",
            "Use a SQL database or an SQL database.",
            "A unique name for an unusual user.",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        self.contrast("(cons 'a empty) holds a empty list.", "(cons 'a empty) holds an empty list.")

    def test_context_and_word_breaks(self):
        for old, new in (
            ("The the apple is a unusual color.", "The apple is an unusual color."),
            ("A test of of an user.", "A test of a user."),
            ("Learn- ing about a tunction.", "Learning about a function."),
            ("Conterence and Jourmal", "Conference and Journal"),
            ("Please lmport the file.", "Please import the file."),
        ):
            with self.subTest(old=old):
                self.contrast(old, new)

    def test_ambiguity_and_protected_examples(self):
        for text in (
            "The example shows that that idea is useful.",
            "They had had a unique experience.",
            "An hour is a unit of time.",
            "Paris in the the springtime.",
            "This is a block of of text.",
            "non- linear, well- known",
            "Use \x60tunction\x60 or https://example.com/Conterence",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_repeat_near_misaligned_symbols_is_a_diagnostic(self):
        for text, span in [
            ("🙂 중간값은 [to to 15]에 있다.", "to to"),
            ("It starts with an an- object.", "an an"),
            ("The range goes from to to zero.", "to to"),
            ("The graph of of is on page two.", "of of"),
            ("A TITLE THE the next step.", "THE the"),
        ]:
            with self.subTest(text=text):
                (hit,) = self.check.find(text)
                self.assertEqual(hit["rule"], "en.repeat")
                self.assertTrue(hit["review_only"])
                self.assertEqual(hit["offset"], text.index(span) + 1)
                self.assertEqual(hit["before"], hit["after"])
                self.assertEqual(hit["before"], span)
                self.assertFalse(EnglishChecker(ignore=[span]).find(text))

    def test_repeat_in_explanations_and_stack_contents(self):
        for text in [
            '패턴 "the the"로 중복되는 단어를 찾아낸다.',
            "This literally means ‘the the people.’",
            "피연산자 스택 (연산 후) this this, this",
            "Operand stack: this this, this",
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        self.contrast('He said, "the the keys are missing."', 'He said, "the keys are missing."')
        self.contrast("We opened the the window.", "We opened the window.")

    def test_ocr_context_and_document_isolation(self):
        self.assertEqual(self.check.find("Morgan Kautmann")[0]["after"], "Kaufmann")
        self.assertEqual(self.check.find("Dr Kautmann"), [])
        self.assertEqual(self.check.find("a edge against inflation")[0]["after"], "a hedge")
        self.assertEqual(self.check.find("Teh et al."), [])
        self.assertEqual(self.check.find("Teh 등은 주장했다."), [])

    def test_context_guards(self):
        for old, new in [
            ("Teh group", "The group"),
        ]:
            with self.subTest(text=old):
                self.contrast(old, new)
        for text in (
            "in loco parentis",
            "Teh, J.",
            "queueing",
            "pthread",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_context_before_nearest_word(self):
        for old, new in [
            ("United itates", "United States"),
            ("serise of scale", "sense of scale"),
            ("charige the subject", "change the subject"),
            ("assump tion", "assumption"),
            ("equential gradient descen", "sequential gradient descent"),
        ]:
            with self.subTest(text=old):
                self.contrast(old, new)
        for text in (
            "in loco parentis",
            "expec-",
            "respec-",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        self.assertEqual(EnglishChecker(ignore=["assump tion"]).find("assump tion"), [])

    def test_document_disambiguates_similar_ocr_candidates(self):
        for evidence, expected in (
            ("buffer " * 5, ["buffer"]),
            ("butter " * 5, ["butter"]),
            ("butter buffer " * 5, []),
            ("buffer " * 4, []),
        ):
            with self.subTest(evidence=evidence):
                vocab = self.check.document_vocabulary([evidence, "butfer"])
                hits = self.check.find("butfer", vocabulary=vocab)
                self.assertEqual([h["after"] for h in hits], expected)
        self.assertFalse(self.check.find("butfer"))
        vocab = self.check.document_vocabulary(["seem " * 7, "It would seein that"])
        self.assertEqual(self.check.find("It would seein that", vocabulary=vocab)[0]["after"], "seem")
        self.contrast("The build falled.", "The build failed.")

    def test_dictionary_evidence_cannot_override_syntax(self):
        for s, other in (
            ("inode", "mode"),
            ("speling[idx]", "spelling"),
            ("[speling.Field]", "spelling"),
            ("inutable", "mutable"),
            ("ofter", "offer"),
            ("forin-", "form"),
            ("an interest in seein", "seem"),
        ):
            with self.subTest(s=s):
                vocab = self.check.document_vocabulary([s, (other + " ") * 20])
                self.assertFalse(self.check.find(s, vocabulary=vocab))
        self.assertEqual(self.check.find("speling[12]")[0]["after"], "spelling")

    def test_no_change(self):
        for text in [
            "Global warming and continuous motion.",
            "The detective detects the error.",
            "This mature system might have been ready.",
            "GETFIELD lastld",
            "https://example.com/teh user@speling.org TehService my_speling",
            "They said ‘teh’ is a typo.",
            "tather",
        ]:
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])

    def test_homonyms_and_corpus_support(self):
        for text in (
            "The callee returned the encodings.",
            "The problem was realised.",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.check.find(text), [])
        text = "The enviroment is quiet."
        hist = self.check.document_vocabulary([text, "environment environment"])
        self.assertEqual(self.check.find(text, vocabulary=hist)[0]["after"], "environment")
        self.assertEqual(
            self.check.find(text, vocabulary=self.check.document_vocabulary([text]))[0]["after"],
            "environment",
        )
        hist = self.check.document_vocabulary([text] * 4 + ["environment environment"])
        self.assertEqual(self.check.find(text, vocabulary=hist), [])

    def test_hyphenated_line_endings(self):
        hit = self.check.find_boundary("The learn-", "ing process.")[0]
        self.assertEqual((hit["before"], hit["after"], hit["offset"]), ("learn-¶ing", "learning", 5))
        self.assertEqual(self.check.find_boundary("well-", "known"), [])
        self.assertEqual(self.check.find_boundary("https://example.org/learn-", "ing"), [])

    def test_repeated_ocr_letter_uses_document_evidence(self):
        for evidence, expected in (
            ("shirt " * 6, ["shirt"]),
            ("shift " * 5, ["shift"]),
            ("shirt shift " * 6, []),
            ("shirt " * 4, []),
            ("shirt " * 9 + "shift " * 3, ["shirt"]),
            ("shirt " * 2 + "shift " * 9, ["shift"]),
        ):
            with self.subTest(evidence=evidence):
                text = '이름은 "shitt"입니다.'
                vocab = self.check.document_vocabulary([evidence, text])
                hits = self.check.find(text, vocabulary=vocab)
                self.assertEqual([h["after"] for h in hits], expected)
                for hit in hits:
                    self.assertEqual((hit["before"], hit["offset"]), ("shitt", 6))

    def test_repeated_ocr_letter_controls(self):
        vocab = self.check.document_vocabulary(["shirts " * 9, "shitts"])
        self.assertEqual(self.check.find("Shitts", vocabulary=vocab)[0]["after"], "Shirts")
        for text in ("shitts.html", "the shirts", "two shifts", "shitts == 1"):
            self.assertEqual(self.check.find(text, vocabulary=vocab), [])
        other = self.check.document_vocabulary(["sorter " * 8, "sotter"])
        self.assertEqual(self.check.find("sotter", vocabulary=other)[0]["after"], "sorter")
        self.assertEqual(self.check.find("sotter")[0]["after"], "softer")
        checker = EnglishChecker(ignore=["shitts"])
        self.assertEqual(checker.find("shitts", vocabulary=vocab), [])
