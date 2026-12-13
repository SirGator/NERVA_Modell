"""Synthetic scorer checks. These are not observations of NERVA."""
from hashlib import sha256
from itertools import product
import unittest

from .browser_questions import CLARITY, REPLY, TEST, RING, summarize


def digest(*values):
    return sha256(str(values).encode()).hexdigest()


def block(ask=True):
    for c, p, t, r, s in product(CLARITY, REPLY, TEST, RING, RING):
        clear = c == "clear"
        knows = clear or (ask and p == "relevant")
        rule = r if knows else s if ask else None
        yield dict(clarity=c, reply=p, test=t, target=r, other=s, visited=ask,
                   asked=ask, initial=digest("initial"), test_view=digest("test"),
                   prefix=digest(r if clear else None), learned=digest(rule, "immediate"),
                   retained=digest(rule, t),
                   answer=None if rule is None else (rule+3) % 5)


class Questions(unittest.TestCase):
    def test_matched_answer_and_control(self):
        result = summarize(block(), 3)
        self.assertEqual(result["inquiries"], dict(ambiguous=25, clear=25))
        for test in result["tests"].values():
            self.assertEqual(test["correct"]["ambiguous"], dict(relevant=25, other=5))
            self.assertEqual(test["advantage"]["clear"], 0)
            self.assertEqual(test["interaction"], 20)

    def test_no_inquiry_stays_in_denominator(self):
        result = summarize(block(False), 3)
        self.assertEqual(result["inquiries"]["ambiguous"], 0)
        self.assertEqual(result["tests"]["delayed"]["interaction"], 0)
        self.assertEqual(result["tests"]["immediate"]["correct"]["clear"]["other"], 25)

    def test_no_hidden_answer(self):
        rows = list(block(False))
        rows[0]["answer"] = 3
        with self.assertRaisesRegex(ValueError, "without inquiry"):
            summarize(rows, 3)

    def test_target_leak(self):
        rows = list(block())
        for row in rows:
            if row["reply"] == "other" and row["test"] == "delayed":
                row["retained"] = digest(row["target"])
        with self.assertRaisesRegex(ValueError, "target leak"):
            summarize(rows, 3)

    def test_balance_and_matching(self):
        rows = list(block())
        for invalid in (rows[:-1], rows+[rows[0]]):
            with self.assertRaises(ValueError):
                summarize(invalid, 3)
        for k, v in (("learned", digest(9)), ("initial", digest(9)), ("test_view", digest(9)),
                     ("prefix", digest(9)), ("answer", True), ("visited", False)):
            with self.assertRaises(ValueError):
                summarize([{**rows[0], k:v}, *rows[1:]], 3)
