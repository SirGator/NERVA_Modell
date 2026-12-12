import unittest

import numpy as np
from .dendrite import ARMS, Dendrites, G, K, LIMIT, schedule


class LocalCurrent(unittest.TestCase):
    def test_equal_frequency_and_variable_drive(self):
        rng = np.random.default_rng(71)
        a,b = rng.integers(0,256,(2,G),dtype=np.int64)
        z = rng.integers(0,1025,(4,K),dtype=np.int64)
        d = Dendrites()
        for x,v in zip((a,b,b,a),z,strict=True):
            d.advance(x,v,True)
        diff = z[0]+z[3]-z[1]-z[2]
        expected = 4*diff*np.sum((a-b)**2)
        for x,y in ((a,expected),(b,-expected)):
            self.assertEqual(d.advance(x,z[0],False)["current"],y.tolist())
            self.assertEqual(d.n,4)

    def test_constant_and_extent(self):
        self.assertLess(G*LIMIT**3*255**2*1024, 2**63)
        d = Dendrites()
        x,z = np.full(G,255), np.full(K,1024)
        for i in range(4):
            self.assertEqual(d.advance(x,z*i//3,True)["current"], [0]*K)
        self.assertEqual(d.advance(0*x,z,False)["current"], [0]*K)

    def test_balanced_demos(self):
        for arm in ARMS:
            for cue in 'bnkq':
                rows = [(t,d) for t,c,d in schedule(arm) if c == cue]
                self.assertEqual([t for t,d in rows],[14,15,15,14])
                self.assertEqual(sum(d for t,d in rows),2)
                self.assertEqual(sum(d for t,d in rows if t == 14),dict(matched=2,crossed=0,mixed=1)[arm])
