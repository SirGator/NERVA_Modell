"""Small raster and local-contact controls independent of the guest."""
import unittest
import numpy as np
from .local_pattern import Contacts, observe, patterns


class PatternTest(unittest.TestCase):
    def test_reference_full_raster(self):
        for shape in ((1,1),(3,2),(13,17)):
            rng = np.random.default_rng(411)
            a,b = rng.integers(0,154,(2,*shape),dtype=np.int16)
            want = []
            for base, sign in ((0,1),(512,-1)):
                windows = np.lib.stride_tricks.sliding_window_view(
                    np.pad((b-a)*sign >= 72,1),(3,3))
                codes = windows.reshape(-1,9) @ (1 << np.arange(9))
                want.extend(base+int(i) for i in sorted(set(codes)-{0}))
            self.assertEqual(patterns(a,b),want)
            self.assertEqual(patterns(None,b),[])
            self.assertEqual(patterns(a,a),[])

    def test_threshold_and_position(self):
        a = np.zeros((12,13),np.uint16)
        b = a.copy()
        b[4,3] = 71
        self.assertFalse(patterns(a,b))
        b[4,3] = 72
        want = [1<<i for i in range(9)]
        self.assertEqual(patterns(a,b),want)
        self.assertEqual(patterns(a,np.roll(b,3,axis=1)),want)
        self.assertEqual(patterns(b,a),[512+i for i in want])

    def test_hysteresis_and_silence(self):
        m = Contacts()
        active = list(range(1,9))
        self.assertEqual(observe(m,active,5)["fired"],[])
        for _ in range(10):
            self.assertEqual(observe(m,active,5)["fired"],[5])
        self.assertEqual(observe(m,active,None)["up"],0)
        self.assertEqual(observe(m,active,5)["up"],0)
        self.assertEqual(observe(m,active[:-1],5,False)["fired"],[])
        self.assertEqual(observe(m,active,6,False)["formed"],0)
        self.assertEqual(observe(m,active,6)["formed"],8)
        self.assertEqual(observe(m,active,None)["fired"],[5,6])
        for k in range(4):
            self.assertEqual(observe(m,[],5)["removed"],8 if k==3 else 0)
        self.assertEqual(observe(m,active,None)["fired"],[6])
