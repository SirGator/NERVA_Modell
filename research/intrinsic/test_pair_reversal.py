import unittest
import numpy as np
from . import pair_reversal as pair


class Reversal(unittest.TestCase):
    def test_permutation(self):
        x = np.arange(4096,dtype=np.int64)
        y = pair.swap(x)
        for group in range(16):
            for a in range(16):
                for b in range(16):
                    self.assertEqual(y[256*group+16*a+b],x[256*group+16*b+a])
        np.testing.assert_array_equal(x,pair.swap(y))
        np.testing.assert_array_equal(pair.project(x)["symmetric"],pair.project(y)["symmetric"])
        np.testing.assert_array_equal(pair.project(x)["antisymmetric"],-pair.project(y)["antisymmetric"])

    def test_masks(self):
        x = pair.project(np.ones(4096,dtype=np.int64))
        for k,r in (("right",range(8)),("down",range(8,16)),
                    ("near",[0,1,2,3,8,9,10,11]),("far",[4,5,6,7,12,13,14,15])):
            self.assertEqual(x[k].sum(),2048)
            self.assertEqual(np.flatnonzero(x[k].reshape(16,256).all(1)).tolist(),list(r))

    def test_covariance(self):
        rng = np.random.default_rng(16)
        n = 96
        x = rng.integers(0,256,(n,4096),dtype=np.int64)
        z = rng.integers(0,1025,(n,29),dtype=np.int64)
        t = rng.integers(0,256,4096,dtype=np.int64)
        def coefficients(a):
            return n*z.T@a-np.outer(z.sum(0),a.sum(0))
        w = coefficients(x)
        v = n*t-x.sum(0)
        out = pair.currents(w,v)
        for k,y in pair.project(x).items():
            direct = coefficients(y)@(n*pair.project(t)[k]-y.sum(0))
            factor = 2 if k in ("symmetric","antisymmetric") else 1
            base = "original" if k=="swapped" else k
            np.testing.assert_array_equal(direct,np.array(out[base])*factor)
