"""E14. Conditions, disjoint alphabets and visible-response boundary."""
from collections import Counter
import unittest

from . import span


class SpanTest(unittest.TestCase):
    def test_probes(self):
        for seed in (7811,7813):
            self.assertCountEqual(span.probes(seed),span.DISPLAYS)
        self.assertEqual(len(set(span.DISPLAYS)),80)
        self.assertEqual(len(set(span.FRESH)),36)
        self.assertEqual(Counter(c.replace(" ","") for c in span.FRESH),
                         dict.fromkeys("e i m w ee ii mm ww ei im mw we".split(),3))
        self.assertEqual(Counter(span.expected(c) for c in span.FRESH),dict(a=12,d=24))
        for c in span.FRESH:
            with self.assertRaises(ValueError):
                span.grid.target(c)

    def test_forks(self):
        plan = list(span.units())
        self.assertEqual(sum(r[3] for r in plan),632)
        self.assertEqual([r[0] for r in plan if r[2]=="blind"],list("BDLHNF"))
        self.assertTrue(all(r[5] is None for r in plan if r[2]=="blind"))
        self.assertTrue(all(r[4]=="base" for r in plan[2::2]))
        self.assertEqual(span.LAGS,dict(D=300,L=600,H=None,N=None,F=None))

    def test_first_visible_answer_only(self):
        for arm in "DLHN":
            cases = []
            def reply(j,cue,example,feedback):
                self.assertIsNone(feedback)
                self.assertEqual(j,len(cases))
                cases.append((cue,example))
                return (None,"d","a")[j%3]
            span.practice(arm,24,reply)
            for i,(cue,example) in enumerate(cases):
                self.assertEqual(cue,span.TRAIN[i%12])
                error = (None,"d","a")[i%3]!=span.expected(cue)
                show = arm in "DL" or (arm=="H" and i>=12 and error)
                self.assertEqual(example,span.expected(cue) if show else None)

    def test_invalid_inputs(self):
        for arm,n in (("B",24),("F",24),("D",25),("N",24.0)):
            with self.assertRaises(ValueError):
                span.practice(arm,n,None)
        with self.assertRaises(ValueError):
            span.practice("H",24,lambda *args: 0)
