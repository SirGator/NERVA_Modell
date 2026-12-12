import unittest
import numpy as np
from . import context_lag, dendrite


class Lag(unittest.TestCase):
    def test_strictly_previous_frame(self):
        d = dendrite.Dendrites()
        def x(i):
            return np.full(4096,i,dtype=np.int64)
        def z(i):
            return np.full(29,i,dtype=np.int64)
        d.advance(x(0),z(0),True)
        d.advance(x(1),z(1),True)
        frames = [x(3),x(0),x(1),x(0)]
        result,delta = context_lag.decompose(d,frames)
        self.assertEqual([v[0] for v in result["original"]],[-4096,4096,-4096])
        self.assertEqual([v[1] for v in result["delay"]],[20480,-4096,4096])
        self.assertEqual([v[2] for v in result["middle"]],[-4096,-4096,-4096])
        self.assertEqual(delta.tolist(),[8192]*29)
        self.assertEqual(d.n,2)

    def test_no_effect_with_constant_statistics(self):
        rng = np.random.default_rng(77)
        images = [rng.integers(0,256,4096,dtype=np.int64) for _ in range(3)]
        d = dendrite.Dendrites()
        for x in images:
            d.advance(x,np.ones(29,dtype=np.int64),True)
        results,delta = context_lag.decompose(d,images+[images[1]])
        self.assertFalse(np.any(delta))
        for values in results.values():
            self.assertFalse(np.any(values))
