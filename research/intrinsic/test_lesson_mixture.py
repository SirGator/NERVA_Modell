import unittest

import numpy as np
from . import lesson_mixture as app


class Mixture(unittest.TestCase):
    def test_expansion(self):
        rng = np.random.default_rng(72)
        a,b = app.Dendrites(),app.Dendrites()
        def image():
            return rng.integers(0,256,a.sx.shape)
        for d in (a,b):
            for _ in range(4):
                d.advance(image(),rng.integers(0,1025,d.sz.shape),True)
        q,r = image(),image()
        p = app.expansion(a,b,q)
        for i,j in ((0,0),(1,0),(0,1),(1,1),(2,6),(1,4)):
            n = i*a.n+j*b.n
            sx,sz,sxz = [i*getattr(a,k)+j*getattr(b,k) for k in ("sx","sz","sxz")]
            values = [app.evaluate(row,i,j) for row in p]
            np.testing.assert_array_equal(values,(n*sxz-np.outer(sz,sx)) @ (n*q-sx))
        np.testing.assert_array_equal(sum(app.contrast(a,b,q,r)),(p-app.expansion(a,b,r)).sum(1))

    def test_proof_row_is_exact(self):
        fixture = "def w40 : Zeile := ⟨-1, 2, 3, 4⟩"
        app.check_lean(fixture,"w",40,[-1,2,3,4])
        with self.assertRaises(ValueError):
            app.check_lean(fixture,"w",40,[-1,3,2,4])
        with self.assertRaises(ValueError):
            app.check_lean(fixture,"x",40,[-1,2,3,4])

    def test_subset_centering(self):
        from .lesson_phases import selections
        x = np.arange(192).reshape(-1,1)%6
        z = x[:,0]
        q,r = np.array([4]),np.array([1])
        trials = selections(x,z,q,r)
        self.assertEqual(len(trials),63)
        self.assertEqual(len({tuple(t["slots"]) for t in trials}),63)
        self.assertTrue(trials[-1]["separated"])
        self.assertTrue(all(not t["ordered"] for t in trials if len(t["slots"]) == 1))
        self.assertTrue(all(t["ordered"] for t in trials if len(t["slots"]) > 1))
