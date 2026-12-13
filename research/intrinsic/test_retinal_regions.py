import unittest
import numpy as np
from . import retinal_regions as s


class Evaluation(unittest.TestCase):
    def test_blind_pixels(self):
        frames=np.ones((2,256),np.uint8)
        retina=np.tile(np.arange(256),4)

        def copy(batch,cut):
            self.assertIsNone(cut)
            np.testing.assert_array_equal(batch.sum(1),[192]*8)
            return batch[:,retina]

        # A purely feed-forward copy cannot use an unmasked duplicate of a missing pixel.
        self.assertFalse(s.probe(copy,frames,retina).any())

    def test_constant(self):
        truth=np.arange(1024)%19==0
        self.assertEqual(s.balanced(truth,np.ones(1024)),.5)
        self.assertEqual(s.balanced(truth,truth),1)
        self.assertEqual(s.balanced(truth,~truth),0)

    def test_selection(self):
        groups=np.array([0,1,1,2,2])
        activity=np.array([[0,1,1,0,0],[1,1,1,1,1]])
        pick,effect=s.select(groups,activity,np.array([True,False]))
        np.testing.assert_array_equal(pick,groups==2)
        self.assertEqual(effect,-1.)

    def test_no_rewiring_into_self(self):
        source=(np.arange(12)[:,None]+np.arange(1,9))%12
        self.assertTrue(np.array_equal(source,s.validated(dict(source=source),12,source)))
        bad=source.copy()
        bad[1,2]=1
        with self.assertRaisesRegex(ValueError,"graph budget"):
            s.validated(dict(source=bad),12,source)

    def test_partition_repeatability(self):
        src=(np.arange(120)[:,None]+np.arange(1,9))%120
        a,m=s.communities(src,71)
        b,k=s.communities(src,71)
        self.assertEqual(m,k)
        np.testing.assert_array_equal(a,b)


class Intervention(unittest.TestCase):
    def test_minimum_overlap(self):
        from .retinal_overlap import farthest
        from .retinal_trace import exchange
        rng=np.random.default_rng(42)
        for width in (4,16,64):
            idx=rng.permutation(np.repeat(np.arange(256),width))
            pick=np.zeros_like(idx,dtype=bool)
            by_pixel=np.argsort(idx).reshape(256,width)
            k=np.arange(256)%(width+1)
            pick[by_pixel]=np.arange(width)<k[:,None]
            a,b=(f(pick,idx,rng) for f in (exchange,farthest))
            for control in (a,b):
                np.testing.assert_array_equal(control[by_pixel].sum(1),k)
            np.testing.assert_array_equal((b & pick)[by_pixel].sum(1),np.maximum(2*k-width,0))
            self.assertLessEqual(int((b & pick).sum()),int((a & pick).sum()))
