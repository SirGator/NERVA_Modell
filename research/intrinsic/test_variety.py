from collections import Counter
import unittest

import numpy as np
from . import variety_study as lab, variety_audit as audit, variety_contrast as analyse
from .dendrite import Dendrites
from .learning_lag import coefficient


class Variety(unittest.TestCase):
    def test_instruction(self):
        for i in range(34,38):
            self.assertEqual(lab.desk.TASKS[i+4],lab.desk.TASKS[i].replace("Please","Kindly"))
            self.assertFalse(list(lab.desk.taps(i)))
            taps = list(lab.desk.taps(i+4))
            self.assertEqual([keys for keys,_ in taps[-2:]],[["ctrl","s"],["alt","tab"]])
            self.assertGreater(taps[-1][1],2)
        with self.assertRaises(ValueError):
            list(lab.desk.taps(42))

    def test_equal_arms(self):
        reference = [(cue,again) for _,cue,again in lab.lab.lessons("matched")]
        for arm in lab.ARMS:
            lessons = list(lab.lessons(arm))
            self.assertEqual([(cue,again) for _,cue,again in lessons],reference)
            self.assertEqual(sum(bool(lab.lab.teacher(c,a,s)) for _,c,a in lessons for s in range(6)),48)
            for task,cue,again in lessons:
                self.assertEqual(again,(task%2 == 0) != (arm == "crossed"))
                self.assertLess(task,38)
            if arm != "repeat":
                self.assertEqual(Counter((t,c[0]) for t,c,_ in lessons),
                                 Counter((t,k) for k in "bnkq" for t in range(34,38)))
        self.assertEqual(list(lab.lessons("frozen")),list(lab.lessons("varied")))
        self.assertEqual((lab.START,lab.END),(27696,30768))

    def test_held_cases(self):
        cases = list(lab.schedule())
        self.assertEqual(Counter((c.arm,c.task,c.cue) for c in cases),
                         Counter((a,t,k) for a in lab.ARMS for t in range(34,42) for k in "wx"))
        first = Counter((c.task,c.cue) for c in cases[::2])
        self.assertEqual(set(first.values()),{2})
        for i,c in enumerate(cases):
            self.assertEqual((c.part,c.gate,c.count),(i%16,2,6))
            self.assertEqual(lab.lab.teacher([c.cue],False,2),[])
            self.assertEqual([c.external(s) for s in range(6)],[[c.cue],["backspace"],[],[],[],[]])

    def test_scoring(self):
        for base in (34,38):
            records = [dict(trial=i,arm="varied",cue="x",task=base+i,once=i%2==0,silent=i%2==1)
                       for i in range(4)]
            self.assertEqual(audit.quartet(base,records[::-1])["hits"],4)
            self.assertEqual(audit.quartet(base,[dict(r,once=False,silent=True) for r in records])["hits"],2)
            records[2]["once"] = False
            self.assertEqual(audit.quartet(base,records)["responses"],"CS?S")
            records[2]["task"] += 4
            with self.assertRaises(ValueError):
                audit.quartet(base,records)

    def test_marginals(self):
        rng = np.random.default_rng(71)
        a,b = Dendrites(),Dendrites()
        def inputs():
            return rng.integers(0,256,a.sx.shape), rng.integers(0,1025,a.sz.shape)
        q,z = inputs()
        r,t = inputs()
        a.advance(q,z,True)
        with self.assertRaises(ValueError):
            analyse.changes(a,b)
        b.advance(q,t,True)
        a.advance(r,t,True)
        b.advance(r,z,True)
        self.assertFalse(analyse.changes(a,b)[1].any())
        for _ in range(4):
            a.advance(*inputs(),True)
            b.advance(*inputs(),True)
            paired,marginal = analyse.contrast(a,b,q,r)
            self.assertTrue(marginal.any())
            def direct(d):
                return coefficient(d) @ (d.n*q-d.sx) - coefficient(d) @ (d.n*r-d.sx)
            np.testing.assert_array_equal(paired-marginal,direct(a)-direct(b))
