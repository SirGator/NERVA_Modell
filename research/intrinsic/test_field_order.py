"""Small, exact controls for the offline H246 representation comparison."""
import unittest
import numpy as np
from .field_order import dense, diff, hist, pairs, translate, TOP


class FieldOrder(unittest.TestCase):
    def test_histogram_can_lose_order(self):
        a,b = dense([np.array([[0,1,2,0]]), np.array([[0,2,1,0]])])
        self.assertEqual(hist(a),hist(b))
        self.assertNotEqual(hist(pairs(a,1,True)),hist(pairs(b,1,True)))
        self.assertEqual(hist(pairs(a,1,False)),hist(pairs(b,1,False)))

    def test_wide_gap_and_translation(self):
        a,b,c = dense([np.array([row]) for row in
                       ([0,0,1,0,2,0,0,0], [0,0,2,0,1,0,0,0], [0,0,0,1,0,2,0,0])])
        for step in (1,2):
            h = lambda g: hist(pairs(g,step,True))
            self.assertEqual(h(a),h(c))
            self.assertEqual(h(a)==h(b),step==1)

    def test_common_lossless_ids_and_signed_counts(self):
        a,b = dense([np.array([row],dtype=np.uint64) for row in
                     ([0,2**64-1,2**64-1],[0,2**64-1,0])])
        delta,stat = diff(hist(a),hist(b))
        self.assertEqual(delta,{0:1,1:-1})
        self.assertEqual(stat,dict(changed=2,l1=2,lost=0,gained=0))
        self.assertEqual(len(hist(pairs(a,1,True))),2)
        with self.assertRaises(ValueError):
            pairs(a,3,True)

    def test_translation_keeps_terminal_and_rejects_clipping(self):
        g=np.full((220,80),150,dtype=np.int16)
        g[TOP,1]=0
        g[160,10]=0
        moved=translate(g)
        self.assertEqual((moved[TOP,23],moved[TOP,1],moved[160,10]),(0,150,0))
        g[TOP,-1]=0
        with self.assertRaisesRegex(ValueError,"cropped"):
            translate(g)
