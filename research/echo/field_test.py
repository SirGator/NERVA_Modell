import unittest

from . import field
from .lesson import process


class FieldTests(unittest.TestCase):
    def test_blind_probes_are_not_continued(self):
        plan = list(field.units())
        self.assertEqual(sum(block[3] for block in plan),364)
        learned = set()
        for arm,stage,phase,n,parent,child in plan:
            if parent:
                self.assertIn(parent,learned)
            if phase=="blind":
                self.assertEqual((n,parent,child),(56,arm,None))
            else:
                self.assertNotIn(child,learned)
                learned.add(child)
                if phase=="lesson":
                    self.assertEqual(len(field.demonstrations(arm,"normal")),n)
        self.assertEqual(learned,set(field.ARMS))

    def test_only_misleading_examples_use_the_layout(self):
        for arm in field.LAGS:
            a,b = [field.demonstrations(arm,l) for l in ("normal","reverse")]
            if arm=="wrong":
                self.assertEqual(a,[("x","d"),("xx","a")]*6)
                self.assertEqual(b,a[::-1])
            else:
                self.assertEqual(a,b)
                self.assertTrue(all(k==field.expected(c) for c,k in a))
        self.assertIsNone(field.expected(None))

    def test_reject_unregistered_sizes_and_fresh_guidance(self):
        for phase,n,seed in [("free",4,1),("free",True,1),("free",256,-1),
                             ("free",1024,2**64),("lesson",0,91),("floor",256,91)]:
            with self.assertRaises(ValueError), process("absent",7811,phase,"dest",field=(n,seed)):
                self.fail()
