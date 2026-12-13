"""H184. Exact boundaries, ties, degenerate intervals and common thresholds."""
from fractions import Fraction
import unittest

import numpy as np
from .majority_threshold import intervals, result


class ThresholdTests(unittest.TestCase):
    def test_strict_common_breakpoints(self):
        a = np.array([0,2,4,3], dtype=np.int64)
        z = np.array([[0,0],[1,2],[2,1],[0,2]], dtype=np.int64)
        rows = list(intervals(a,z))
        self.assertEqual([lo for lo,_,_,_ in rows],
                         [0,Fraction(1,4),Fraction(1,2),Fraction(2,3),1])
        self.assertEqual(rows[-1][:3],(1,1,True))
        self.assertFalse(rows[-1][3].any())
        for j in range(121):
            x = Fraction(j,120)
            bits, = (b for lo,hi,end,b in rows if lo <= x < hi or end and x == hi)
            np.testing.assert_array_equal(bits,z*120 > j*a[:,None])
        self.assertEqual(rows[2][3][1].tolist(),[0,1])

    def test_no_activity_or_invalid_counts(self):
        a = np.zeros(3,dtype=np.int64)
        z = np.zeros((3,2),dtype=np.int64)
        only, = intervals(a,z)
        self.assertEqual(only[:3],(0,1,True))
        self.assertFalse(only[3].any())
        for x,y in ((a-1,z),(a,z+1),(a,z-1),(a+1025,z),(a,z[:2]),(a.astype(float),z)):
            with self.assertRaises(ValueError):
                list(intervals(x,y))

    def test_zero_and_wrong_order(self):
        v = np.tile([0,-1],(2,4))
        self.assertEqual(result(v)["complete"],4)
        v[0,0] = -1
        self.assertEqual(result(v)["hits"],15)
        self.assertEqual(result(v)["complete"],3)
        self.assertEqual(result(0*v)["hits"],8)
        self.assertEqual(result(0*v)["complete"],0)
