"""E11. Ensure that no held-out task or hidden score can select instruction."""
import unittest
from . import contrast as c


class ContrastTutor(unittest.TestCase):
    def lesson(self,arm,first,other=None,rotated=None):
        rows = []
        def perform(j,cue,example=None):
            self.assertEqual(j,len(rows))
            self.assertEqual(cue,c.TRAIN[j//7])
            rows.append(example)
            return first[j//7] if j%7==0 else other
        mask = c.practice(arm,56,perform,rotated=rotated)
        self.assertEqual(len(rows),56)
        for i,show in enumerate(mask):
            self.assertEqual(rows[i*7:i*7+7],[None]+["ad"[i%2] if show else None]*5+[None])
        return mask

    def test_only_first_visible_reply_matters(self):
        answers = ("a",None,"d","d","a","a",None,"a")
        mask = (False,True,True,False,False,True,True,True)
        for arbitrary in ("a","d",None):
            self.assertEqual(self.lesson("A",answers,arbitrary),mask)
            self.assertEqual(self.lesson("D",answers,arbitrary),(True,)*8)
            self.assertEqual(self.lesson("U",answers,arbitrary),(False,)*8)
        for step,arm in enumerate("RP",1):
            shift = mask[-step:]+mask[:-step]
            self.assertEqual(self.lesson(arm,answers,rotated=shift),shift)

    def test_invalid_inputs(self):
        for arm,mask in (("R",None),("P",(True,)*7),("P",(1,)*8),("A",(False,)*8),
                         ("B",None),("F",None)):
            with self.assertRaises(ValueError):
                self.lesson(arm,("a",)*8,rotated=mask)
        with self.assertRaises(ValueError):
            self.lesson("A",("hidden",)*8)
        with self.assertRaises(ValueError):
            c.practice("A",55,lambda *_:None)

    def test_disjoint_exercises_and_test_copies(self):
        self.assertEqual(len(set(c.DISPLAYS)),72)
        self.assertEqual(len(c.FRESH),28)
        self.assertEqual([c.expected(s) for s in c.FRESH].count("d"),16)
        for cue in set(c.DISPLAYS)-set(c.TRAIN):
            with self.assertRaises(ValueError):
                c.target(cue)
        for seed in (7811,7813):
            self.assertCountEqual(c.probes(seed),c.DISPLAYS)
        schedule = list(c.units())
        self.assertEqual(sum(r[3] for r in schedule),584)
        self.assertEqual([s[4] for s in schedule if s[2]=="blind"],["V64","A","D","U","F"])
        self.assertTrue(all(child is None if phase=="blind" else parent=="V64"
                            for _,_,phase,_,parent,child in schedule))
