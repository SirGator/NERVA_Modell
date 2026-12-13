import unittest
from itertools import product

import numpy as np
from .confirmation_pair import split


class PairedAblation(unittest.TestCase):
    def test_all_signs(self):
        for a,b in product((-1,0,1), repeat=2):
            extra = np.array([[-3],[0],[8]])
            shared,u,v = split(extra,np.array([a]),np.array([b]))
            np.testing.assert_array_equal(shared+u,extra[:,0]*a)
            np.testing.assert_array_equal(shared+v,extra[:,0]*b)
            if a == b:
                self.assertFalse(u.any() or v.any())
            else:
                self.assertFalse(shared.any())

    def test_invalid_sign(self):
        with self.assertRaises(ValueError):
            split(np.zeros((1,1)),np.array([2]),np.array([0]))
