import itertools
import unittest

import numpy as np

from . import order_offset as o


class OrderOffsetTest(unittest.TestCase):
    def test_integer_offset_and_asymmetric_zero(self):
        for copy, wait in itertools.product(range(-5, 6), repeat=2):
            valid = [b for b in range(-10, 11) if copy+b >= 0 > wait+b]
            row = o.classify(copy, wait)
            self.assertEqual(row["integer_offset"], [min(valid), max(valid)] if valid else None)
            self.assertEqual(row["diagnosis"] == "correct", 0 in valid)
        self.assertEqual(o.classify(0, -1)["integer_offset"], [0, 0])
        self.assertEqual(o.classify(1, 0)["diagnosis"], "offset")
        self.assertEqual(o.classify(0, 0)["diagnosis"], "tie")
        self.assertEqual(o.classify(-1, 0)["diagnosis"], "reversed")

    def test_all_nine_sign_pairs(self):
        s, t = np.array(list(itertools.product((-1, 0, 1), repeat=2))).T
        c = np.arange(-4, 5)
        row = o.partition(c, s, t)
        for name, indexes in dict(same=[0, 8], opposite=[2, 6], both_zero=[4],
                                  copy_zero=[3, 5], wait_zero=[1, 7]).items():
            group = row["groups"][name]
            self.assertEqual(group["count"], len(indexes))
            self.assertEqual(group["sum"], sum(c[i]*(s[i]+t[i]) for i in indexes))
            self.assertEqual(group["delta"], sum(c[i]*(s[i]-t[i]) for i in indexes))
        self.assertEqual(row["groups"]["both_zero"]["nonzero"], 0)
        self.assertEqual(row["positive"]+row["negative"], row["delta"])

    def test_nonpositive_channels_can_hide_positive_contacts(self):
        c = np.zeros(o.G, dtype=np.int64)
        c[[0, 1, -1]] = [2, -3, 1]
        sx = np.full_like(c, o.N)
        q = np.ones((2, o.G), dtype=np.int64)
        q[:, :2] = [[2, 2], [0, 0]]
        q[:, -1] = [1, 2]
        row = o.compare(c, sx, q)
        self.assertTrue(row["nonpositive_channels_only"])
        self.assertEqual(row["contacts"]["delta"][:2], [4, -6])
        self.assertEqual(row["channels"]["R4"]["delta"], -2)
        self.assertEqual(row["channels"]["D96"]["delta"], -1)
        self.assertEqual(row["channels"]["D96"]["without"], o.classify(-1, 1))
        self.assertEqual(row["positive"], 4)
        c[1] = -1
        self.assertFalse(o.compare(c, sx, q)["nonpositive_channels_only"])

    def test_invalid_signs_and_dimensions(self):
        x = np.ones(2, dtype=np.int64)
        for c, s, t in ((x, x, 2*x), (x, x, x[:1]), (x*o.BOUND+1, x, x), (x.astype(float), x, x)):
            with self.assertRaises(ValueError):
                o.partition(c, s, t)
        with self.assertRaises(ValueError):
            o.compare(x, x, np.stack((x, x)))


if __name__ == "__main__":
    unittest.main()
