import unittest
import numpy as np
from . import learning_lag as lag


class LearningLag(unittest.TestCase):
    def test_same_mean_opposite_response(self):
        x,z = np.zeros((2,4096),dtype=np.int64),np.zeros((2,29),dtype=np.int64)
        x[0,0] = z[0,0] = 1
        readers = lag.histories(x[1],x,z)
        a,b = readers["original"],readers["lag"]
        q = x[0]
        self.assertEqual((a.current(q)[0],b.current(q)[0]),(1,-1))
        d,e = lag.split(a.d,b.d,q,a.current(q),b.current(q))
        self.assertEqual((d[0],e[0]),(-2,0))

    def test_shift_identities_at_limit(self):
        rng = np.random.default_rng(162)
        x = rng.integers(0,256,(97,4096),dtype=np.int64)
        z = rng.integers(0,1025,(96,29),dtype=np.int64)
        readers = lag.histories(x[0],x[1:],z)
        self.assertEqual({m:r.d.n for m,r in readers.items()},
                         dict(original=96,lag=96,repeat=96,current95=95,lag95=95))
        for name in ("lag","repeat"):
            a,b = readers["original"],readers[name]
            lag.split(a.d,b.d,x[-1],a.current(x[-1]),b.current(x[-1]))
