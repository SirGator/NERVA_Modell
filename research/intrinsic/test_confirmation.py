"""H188. Locality, directional eligibility, expiry, boundedness and ambiguity."""
import unittest
from itertools import product

import numpy as np

from .confirmation import Trace, BOUND, direction, weights, learn
from .dendrite import Dendrites, G, K


class Confirmation(unittest.TestCase):
    def test_expiry(self):
        for repeat in range(1,5):
            for sign in (-1,1):
                t = Trace((1,))
                x = np.array([sign])
                t.observe(x,x)
                self.assertEqual(t.extra().item(),0)
                for _ in range(repeat-1):
                    t.observe(x,0*x)
                event,lag = t.observe(x,x)
                self.assertEqual(event.item(),repeat <= 2)
                self.assertEqual(lag.item(),max(0,3-repeat))
                self.assertEqual(t.extra().item(),2*sign if repeat <= 2 else 0)

    def test_local_and_ambiguous(self):
        a,b = Trace((5,)), Trace((5,))
        x = np.array([1,-1,1,1,-1])
        y = np.array([1,-1,-1,0,0])
        for _ in range(2):
            # Two identical local histories, one might be a duplicated stimulus.
            a.observe(x,y)
            b.observe(x,y.copy())
        np.testing.assert_array_equal(a.extra(),b.extra())
        self.assertEqual(a.extra().tolist(),[2,-2,0,0,0])

    def test_cap_washout_revision(self):
        t = Trace((2,))
        x = np.array([1,-1])
        c = BOUND*x
        for _ in range(80):
            t.observe(c,x)
        np.testing.assert_array_equal(t.extra(),8*c)
        for i in range(9):
            np.testing.assert_array_equal(t.extra(i),(8-i)*c)
        for _ in range(8):
            t.observe(c,0*x)
        self.assertFalse(t.extra().any())
        for _ in range(2):
            t.observe(-c,-x)
        np.testing.assert_array_equal(t.extra(),-2*c)

    def test_read_before_write(self):
        t = Trace((1,))
        for i,(p,n,q,old,impulse) in enumerate(product(range(3),range(3),range(9),(-1,0,1),(-1,0,1))):
            t.pos[0], t.neg[0], t.q[0], t.saved[0] = p,n,q,3
            event,_ = t.observe(np.array([old]),np.array([impulse]))
            matches = old == impulse != 0 and bool(p if impulse > 0 else n)
            self.assertEqual(event.item(),matches)
            self.assertEqual(t.q.item(),min(8,q+2) if matches else max(q-1,0))
            self.assertEqual(t.saved.item(),old if matches else 3)
        self.assertEqual(i+1,729)

    def test_no_silent_reinforcement(self):
        d = Dendrites()
        x,z = np.zeros(G,np.int64),np.zeros(K,np.int64)
        d.n = 2
        d.sx[:3] = 4
        d.sz[0] = 1
        d.sxz[0,:3] = 1
        x[:3] = [3,1,0]
        self.assertFalse(direction(d,x,z).any())
        z[0] = 1
        self.assertEqual(direction(d,x,z)[0,:3].tolist(),[1,-1,0])
        t,s = Trace(),Trace(single=True)
        learn(d,x,z,dict(trace=t,single=s))
        self.assertFalse(t.extra().any())
        self.assertEqual(s.extra()[0,:3].tolist(),[0,-4,0])
        np.testing.assert_array_equal(weights(d,t),weights(d))
        z[0] = 2
        with self.assertRaises(ValueError):
            learn(d,x,z,dict(trace=t))
