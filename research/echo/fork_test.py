"""E15. Fixed task dose, isolated probes and response-dependent repeats."""
from collections import Counter
import unittest

from . import fork, span


class ForkTests(unittest.TestCase):
    def test_complete_order_cross_and_forks(self):
        plan = list(fork.units())
        self.assertEqual(len(plan),37)
        self.assertEqual(sum(r[3] for r in plan),858)
        seen = {"base"}
        for arm,_,phase,n,parent,child in plan:
            self.assertIn(parent,seen)
            if phase=="blind":
                self.assertIsNone(child)
                self.assertEqual(n,44)
            else:
                self.assertNotIn(child,seen)
                self.assertEqual(arm,child)
                seen.add(child)
        self.assertCountEqual(fork.CROSS,[a+b for a in "aAbB" for b in "aAbB" if a.lower()!=b.lower()])
        self.assertEqual(len(set(fork.DISPLAYS)),44)
        self.assertFalse(set(fork.FRESH)&set(span.DISPLAYS))
        self.assertEqual(Counter(map(fork.expected,fork.FRESH)),dict(a=12,d=24))

    def test_examples(self):
        tutor = fork.Partner()
        self.assertEqual(tutor.tasks("K"),[(c,span.expected(c)) for c in span.TRAIN[:4]])
        for key in fork.SINGLE+fork.CROSS+("aa","bb"):
            cue = "  g" if key[-1].lower()=="a" else " gl"
            self.assertEqual(tutor.tasks(key),[(cue,span.expected(cue) if key[-1].isupper() else None)])
            self.assertEqual(fork.LAGS[key],300 if key[-1].isupper() else None)

    def test_only_own_first_visible_answer(self):
        for a in ("a","d",None):
            for b in ("a","d",None):
                tutor = fork.Partner()
                with self.assertRaises(ValueError):
                    tutor.tasks("U")
                tutor.practice("a",1,lambda *args:a)
                with self.assertRaises(ValueError):
                    tutor.tasks("V")
                tutor.practice("b",1,lambda *args:b)
                self.assertEqual(tutor.tasks("U"),[("  g",None if a=="a" else "a")])
                self.assertEqual(tutor.tasks("V"),[(" gl",None if b=="d" else "d")])

    def test_blind_inputs_rejected(self):
        for key in ("Z","F","",*fork.FRESH):
            with self.assertRaises(ValueError):
                fork.Partner().tasks(key)
        with self.assertRaises(ValueError):
            fork.Partner().practice("a",1,lambda *args:0)
