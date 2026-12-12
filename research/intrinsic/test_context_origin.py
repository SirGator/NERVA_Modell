"""Small H150 checks independent of archived images and motor arrivals."""
import unittest
import numpy as np
from .context_origin import readouts
from .dendrite import Dendrites, G, K


class FirstObservation(unittest.TestCase):
    def test_exact_contribution_and_zero_boundary(self):
        actual, altered = Dendrites(), Dendrites()
        one, zero = np.ones(K,dtype=np.int64), np.zeros(K,dtype=np.int64)
        dark = np.zeros(G,dtype=np.int64)
        bright = np.full(G,255,dtype=np.int64)
        actual.advance(dark,one,True)
        altered.advance(dark,zero,True)
        for d in (actual,altered):
            d.advance(bright,zero,True)
        state = actual,altered,dark,one
        hi = readouts(state,bright)
        lo = readouts(state,dark)
        self.assertEqual(hi["normal"],[-G*255**2]*K)
        self.assertEqual(lo["normal"],[G*255**2]*K)
        self.assertEqual(hi["first_zero"],hi["neutral"])
        self.assertEqual(lo["first_zero"],lo["neutral"])
        self.assertEqual((actual.n,altered.n),(2,2))

    def test_varying_pictures_and_activation(self):
        a,b = Dendrites(),Dendrites()
        rng = np.random.default_rng(42)
        for i in range(12):
            x = rng.integers(0,256,G,dtype=np.int64)
            z = rng.integers(0,1025,K,dtype=np.int64)
            if not i:
                x0,z0 = x,z
            a.advance(x,z,True)
            b.advance(x,z if i else np.zeros_like(z),True)
        probe = rng.integers(0,256,G,dtype=np.int64)
        values = readouts((a,b,x0,z0),probe)
        contribution = sum((a.n*int(v)-int(s))*(a.n*int(u)-int(s))
                           for v,u,s in zip(probe,x0,a.sx,strict=True))
        self.assertEqual([x-y for x,y in zip(values["normal"],values["first_zero"],strict=True)],
                         [int(v)*contribution for v in z0])
