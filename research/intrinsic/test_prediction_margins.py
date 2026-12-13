"""H235 interval endpoints, ties, zero drive and repeated pixel codes."""
from itertools import product
import unittest

import numpy as np
from .prediction_margins import interval, scope, summary


class MarginTests(unittest.TestCase):
    def test_compare_to_exhaustive_threshold_sweep(self):
        for n in range(6):
            for counts in product(range(n+1),repeat=3):
                for i in range(len(counts)):
                    bounds = interval(n,counts,i)
                    predicted = [t for t in range(n+3) if bounds is not None and
                                 bounds[0]<=t and (bounds[1] is None or t<=bounds[1])]
                    direct = [t for t in range(n+3) if
                              [j for j,v in enumerate(counts) if v and n-v<=t]==[i]]
                    self.assertEqual(predicted,direct)

    def test_tied_or_weaker_target(self):
        self.assertIsNone(interval(8,[4,4],0))
        self.assertIsNone(interval(9,[4,5],0))
        self.assertEqual(interval(9,[4,5],1),[4,4])

    def test_firing_requires_nonzero_excitation(self):
        self.assertEqual(interval(12,[3,0],0),[9,None])
        self.assertIsNone(interval(12,[3,0],1))
        with self.assertRaisesRegex(ValueError,"counts"):
            interval(2,[3,0],1)

    def test_common_tolerance_is_stricter_than_individual_possibility(self):
        cases = [dict(target="l",interval=[0,5],fired=[]),dict(target="p",interval=[6,10],fired=["p"]),
                 dict(target="l",interval=None,fired=["l","p"])]
        result = summary(cases)
        self.assertEqual((result["maximum"],result["possible"],result["observed"]),(1,2,1))

    def test_repeated_code_outside_text_does_not_count_as_exclusive(self):
        grid = np.zeros((150,40),dtype=np.uint64)
        grid[80,0] = grid[127,3] = 100
        grid[128,15] = grid[95,15] = 200
        grid[79,0] = 300
        self.assertEqual(scope(grid,{100,200,300}),dict(total=3,occurrences=5,
                          exclusive=1,columns=[[0,10],[15,22]]))
