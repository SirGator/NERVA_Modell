"""H179. Compare exact polynomials against direct integer evaluation."""
import random
import unittest

import numpy as np
from . import panel_repetition as p


def at(runs,t):
    return next(s for j,s in reversed(runs) if j <= t)


def direct(terms,k):
    return sum((a*k*k+b*k+c)*p.sign(y+m*k) for a,b,c,y,m in terms)


class Repetition(unittest.TestCase):
    def test_exact_zero(self):
        self.assertEqual(list(p.contact_changes(-4,2)),[(2,1),(3,1)])
        self.assertEqual(list(p.contact_changes(3,-2)),[(2,-2)])
        self.assertEqual(list(p.contact_changes(0,-1)),[(1,-1)])
        self.assertEqual(list(p.contact_changes(0,0)),[])
        self.assertEqual(p.trace([(0,0,1,-1,1)])["runs"],[[0,False],[1,True]])
        self.assertEqual(p.trace([(0,0,-1,-1,1)])["runs"],[[0,True],[2,False]])

    def test_tangent_and_unbounded_linear_tail(self):
        n = 10**32
        self.assertEqual(p.trace([(-1,2*n,-n*n,1,0)])["runs"],
                         [[0,False],[n,True],[n+1,False]])
        self.assertEqual(p.trace([(0,1,-n,1,0)])["runs"],[[0,False],[n,True]])
        self.assertEqual(p.trace([(0,0,0,0,0)])["runs"],[[0,True]])

    def test_random_profiles(self):
        rng = random.Random(179)
        for _ in range(200):
            terms = [[rng.randrange(-25,26) for _ in range(5)] for _ in range(11)]
            r = p.trace(terms)
            cert = r["certificate"]
            self.assertEqual(r["initial"],direct(terms,0))
            for t in range(100):
                self.assertEqual(at(r["runs"],t),direct(terms,t) >= 0)
            for t in (0,1,2,10**24):
                self.assertEqual(p.value(cert["abc"],t),direct(terms,cert["start"]+t))
            self.assertIs(p.tail(cert["abc"]),r["runs"][-1][1])
            for t,state in r["runs"][1:]:
                self.assertNotEqual(direct(terms,t-1)>=0,state)
                self.assertEqual(direct(terms,t)>=0,state)

    def test_counting_repeated_observations(self):
        rng = np.random.default_rng(179)
        x,z = rng.integers(0,256,(21,23)),rng.integers(0,1025,(21,4))
        q = rng.integers(0,256,23)
        def model(x,z):
            return p.boundary.Counts(len(x),x.sum(0),z.sum(0),z.T@x)
        terms = list(p.terms(model(x[:5],z[:5]),model(x[5:],z[5:]),q,1))
        for t in range(10):
            d = model(np.concatenate([x[:5]]+[x[5:]]*t),np.concatenate([z[:5]]+[z[5:]]*t))
            self.assertEqual(direct(terms,t),int((d.n*d.sxz[1]-d.sz[1]*d.sx)@np.sign(d.n*q-d.sx)))

    def test_joint_at_simultaneous_changes(self):
        rows = [dict(task=50,runs=[[0,True],[3,False],[4,True]]),
                dict(task=51,runs=[[0,True],[1,False],[3,True],[4,False]])]
        self.assertEqual(p.joint(rows),[[1,3],[4,None]])
        rows[1]["task"] = 52
        self.assertEqual(p.joint(rows),[[0,1]])


if __name__ == "__main__":
    unittest.main()
