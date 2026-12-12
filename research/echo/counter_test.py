from collections import Counter
import unittest

from .counter import ARMS, demonstrations, practice, units


class CounterTests(unittest.TestCase):
    def test_examples_matched_except_for_singleton_placement(self):
        for first in "xy":
            control,contrast = [demonstrations(first+k) for k in "01"]
            self.assertEqual(control,[s.strip() for s in contrast])
            self.assertEqual(Counter(contrast),{"x ":6," x":6,"xx":12})
            self.assertEqual([s for s in contrast if s.strip()=="x"],["x "," x"]*6)
            self.assertEqual(control[0],"x" if first=="x" else "xx")
            shown = []
            practice(first+"1",24,lambda j,c,e:shown.append(e))
            self.assertEqual(shown,["a" if c=="x" else "d" for c in control])
        with self.assertRaises(ValueError):
            practice("x1",25,None)

    def test_only_matched_parent_and_independent_probe(self):
        plan = list(units())
        self.assertEqual(len(plan),8)
        for j,key in enumerate(ARMS):
            self.assertEqual(plan[j*2],(key,"training","lesson",24,key[0]+"450-24",key))
            self.assertEqual(plan[j*2+1],(key,"immediate","blind",26,key,None))
