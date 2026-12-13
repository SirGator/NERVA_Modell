"""Synthetic checks of paired membership, unobserved inputs, transfer and exchange timing."""
import unittest
import numpy as np
from . import retinal_wording as w


class WordingTest(unittest.TestCase):
    def test_strata_saturate_the_lower_bound(self):
        pick=np.array([1,1,1,0,1,0,0,0,1,1],bool)
        strata=np.repeat([0,5,7],[4,4,2])
        result=w.minimal(pick,strata,np.random.default_rng(42))
        for label,overlap in ((0,2),(5,0),(7,2)):
            m=strata==label
            self.assertEqual(pick[m].sum(),result[m].sum())
            self.assertEqual((pick & result & m).sum(),overlap)

    def test_degree_and_sensor_jointly(self):
        retina=np.tile(np.arange(256),4)
        chosen=np.arange(1024)<256
        degree=np.repeat([3,5,4,3],256)
        cuts=w.masks(retina,chosen,degree,71)
        self.assertEqual(cuts.shape,(13,1024))
        np.testing.assert_array_equal(cuts[0],chosen)
        for mask in cuts[1:]:
            np.testing.assert_array_equal(np.bincount(retina[mask]),np.ones(256))
        self.assertFalse(cuts[5:9,chosen].any())
        for mask in cuts[9:]:
            np.testing.assert_array_equal(np.sort(degree[mask]),np.sort(degree[chosen]))
            self.assertTrue(mask[-256:].all())

    def test_probe_hides_every_copy_of_one_position(self):
        retina=np.tile(np.arange(256),4)
        frames=np.ones((2,256),np.uint8)
        def echo(masked):
            self.assertEqual(masked.shape,(8,256))
            self.assertTrue((masked.sum(1)==192).all())
            return masked[:,retina]
        probes,hidden=w.active(echo,frames,retina)
        self.assertEqual(probes.shape,(2,4,1024))
        self.assertFalse(hidden.any())
        self.assertEqual(int(probes.sum()),2*4*192*4)

    def test_growth_targets_are_ordered_and_ring_is_protected(self):
        base=np.arange(24).reshape(3,8)
        after=base.copy()
        after[0,2]=33
        after[2,1]=34
        self.assertEqual(w.changes(base,after),([[0,2],[2,1]],[33,34]))
        after[2,7]=35
        with self.assertRaises(ValueError):
            w.changes(base,after)
        after=base.copy()
        after[0,0]=77
        with self.assertRaises(ValueError):
            w.changes(base,after)

    def test_single_class_and_empty_changes(self):
        self.assertIsNone(w.accuracy(np.zeros(4),np.zeros(4)))
        self.assertIsNone(w.accuracy(np.array([]),np.array([])))
        self.assertIsNone(w.fractions(np.array([]),np.array([])))
        actual=np.array([0,0,0,1])
        self.assertEqual(w.accuracy(actual,np.ones(4)),0.5)
        self.assertEqual(w.fractions(actual,np.ones(4)),0.25)

    def test_paired_contrast_and_no_credit_for_control_loss(self):
        q=np.array(w.TASKS)%2==1
        images=np.tile(np.array([[0,1,0,1],[1,0,1,0],[1,0,1,0],[0,1,0,1]]),(4,1))
        images[8:12]=1-images[8:12]
        eye=dict(frames=images,question=q,text=np.array([1,1,0,0],bool),
                 changed=images!=np.tile(images[:4],(4,1)))
        reply=np.repeat(images[None,:,:],13,axis=0)
        reply[0,q]=0
        reply[5:9,q]=0
        arrays=dict(retina=np.arange(4),degree=np.full(4,8),chosen=np.array([1,0,0,0],bool),
                    cuts=np.zeros((13,4),bool),cut_response=reply,late_response=images,
                    chosen_rate=images[:,0])
        score=w.block_scores(eye,arrays,1)
        self.assertIsNone(score[0]["changed"])
        self.assertEqual(score[0]["loss"],[.5,0.])
        self.assertEqual(score[0]["specificity"],0.)
        self.assertEqual(score[0]["controls"]["degree"]["adjusted"],.5)
        self.assertEqual(score[2]["changed"],1.)
        self.assertEqual(score[2]["frozen"],0.)
        self.assertEqual(score[2]["change_count"],16)
        self.assertFalse(score[0]["same_sign"])
        self.assertTrue(score[2]["same_sign"])


if __name__=="__main__":
    unittest.main()
