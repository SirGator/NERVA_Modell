from types import SimpleNamespace
import unittest

import numpy as np
from .repeat_lesson import boundary, coefficient


def learn(x,z):
    return SimpleNamespace(n=len(x),sx=x.sum(0),sz=z.sum(0),sxz=z.T@x)


class RepeatLesson(unittest.TestCase):
    def test_exact_duplication_and_changed_first_pair(self):
        rng = np.random.default_rng(71)
        x,z = rng.integers(0,256,(96,64)),rng.integers(0,1025,(96,29))
        q = rng.integers(0,256,64)
        d = learn(x,z)
        a,b = np.tile(x,(2,1)),np.tile(z,(2,1))
        def signal(r):
            return coefficient(r)@(r.n*q-r.sx)
        e = learn(a,b)
        self.assertFalse(any(boundary(d,e,x[0],z[0],x[0],z[0]).values()))
        np.testing.assert_array_equal(signal(e),8*signal(d))
        a[96],b[96] = x[3],z[4]
        f = learn(a,b)
        self.assertGreater(boundary(d,f,x[0],z[0],x[3],z[4])["coefficients"],0)
        delta = (coefficient(f)-4*coefficient(d))@(2*(d.n*q-d.sx))-coefficient(f)@(x[3]-x[0])
        np.testing.assert_array_equal(signal(f)-8*signal(d),delta)
        a[97,1] += 1
        with self.assertRaises(ValueError):
            boundary(d,learn(a,b),x[0],z[0],x[3],z[4])

    def test_changed_observation_can_reverse_sign(self):
        for values,expected in (([0,1],1),([0,1,0,1],8),([0,1,3,1],-19)):
            x = np.array(values)[:,None]
            d = learn(x,x)
            self.assertEqual((coefficient(d)@(d.n-d.sx)).item(),expected)
