from itertools import product
import unittest
from .context_threshold import limits


class Threshold(unittest.TestCase):
    def test_strict_negative_and_inclusive_zero(self):
        r = limits({1:(0,-1),2:(1,0)})
        self.assertEqual(r["at_zero"],1)
        self.assertFalse(r["feasible"])
        self.assertEqual(r["conflicts"],[[1,2]])

    def test_counts_against_small_exhaustive_search(self):
        for values in product(range(-1,2),repeat=6):
            pairs = {i:values[i:i+2] for i in (0,2,4)}
            r = limits(pairs)
            expected = max(sum(q<a<=p for p,q in pairs.values()) for a in range(-2,3))
            self.assertEqual(r["upper_count"],expected)
            self.assertEqual(r["feasible"],expected==3)
