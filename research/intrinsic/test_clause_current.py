from itertools import product
import unittest

import numpy as np
from . import clause_current as c


class ClauseCurrent(unittest.TestCase):
    def test_exact_bounds(self):
        for values in product(range(-2,3),repeat=4):
            observed = c.threshold(values)
            scores = {r:sum((v>=r)==(j%2==0) for j,v in enumerate(values)) for r in range(-3,4)}
            self.assertEqual(observed["upper_count"],max(scores.values()))
            self.assertEqual(observed["at_zero"],scores[0])
            self.assertEqual(max(0,observed["gap"]),sum(n==4 for n in scores.values()))
        self.assertEqual(c.threshold((0,-1,0,-1))["at_zero"],4)
        self.assertEqual(c.threshold((0,0,0,0))["upper_count"],2)

    def test_interaction_does_not_imply_separability(self):
        control = c.threshold((8,2,1,-1))
        self.assertGreater(control["i"],0)
        self.assertLess(control["upper_count"],4)

    def test_direction_and_cancellation(self):
        x = np.zeros((4,4096),dtype=np.int64)
        x[0,0],x[1,-1] = 4,8
        coeff = np.ones(4096,dtype=np.int64)
        coeff[0] = 2
        expected = np.zeros((2,8),dtype=np.int64)
        expected[0,0],expected[1,7] = 768,-768
        self.assertEqual(c.contributions(x,coeff,96),dict(totals=expected.tolist(),active=2,absolute=1536))
        self.assertEqual(c.interaction((96*x-5)@coeff),0)

    def test_non_linear_encoding_and_signed_pixel_difference(self):
        rgb = np.zeros((4,150,3,3),dtype=np.uint8)
        rgb[0,80,2] = 128
        rgb[2,80,2] = 128
        rgb[1,135,0] = 1
        raw = np.zeros((4,4096),dtype=np.int64)
        raw[:,0] = [0,1,2,1]
        raw[:,1] = [5000,6000,5000,6000]
        x = np.stack([c.ordered_fields.encode(v) for v in raw])
        obs = c.optical(rgb,raw,x)
        self.assertEqual((obs["pixels"],obs["outside"],obs["gained"],obs["lost"]),(2,1,1,1))
