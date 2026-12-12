import unittest

import numpy as np
from . import context_shift as shift, panel_replay as panel, correction_rates as rates
from .dendrite import Dendrites


class Panel(unittest.TestCase):
    def test_histograms_against_full_frame_with_border(self):
        a = np.random.default_rng(175).integers(0,154,(130,107),dtype=np.int16)
        raw = a.copy()
        q = shift.sweep(a,26)
        for x in range(a.shape[1]):
            changed = a.copy()
            changed[:26] = np.roll(a[:26],x,axis=1)
            np.testing.assert_array_equal(q[x],shift.fields.encode(shift.fields.counts(changed)))
        np.testing.assert_array_equal(a,raw)
        with self.assertRaisesRegex(ValueError,"geometry"):
            shift.head(a,34)

    def test_partial_currents_on_both_readers(self):
        d = Dendrites()
        x = np.arange(4096)%256
        z = np.arange(29)
        for i in range(192):
            d.advance((x+i)%256,z+i,True)
        q = np.stack([x,x//2,np.zeros_like(x)])
        for linear in (False,True):
            current,down,rest = shift.components(d,q,linear)
            y = d.n*q-d.sx
            c = shift.coefficient(d)
            terms = c[None,:,:]*(y if linear else np.sign(y))[:,None,:]
            np.testing.assert_array_equal(current,terms[0].sum(1))
            for j,key in enumerate("pz"):
                local = terms[:,shift.k.PORTS.index(key)]
                np.testing.assert_array_equal(down[j],local[:,-256:].sum(1))
                np.testing.assert_array_equal(rest[j],local[:,:-256].sum(1))
        with self.assertRaisesRegex(ValueError,"bounds"):
            shift.components(d,q+1,False)

    def test_crossings_and_cancellation(self):
        witness = shift.contrast([-1,0],[-1,0])
        self.assertEqual((witness["both_needed"],witness["first"],witness["high"]),(1,1,0))
        self.assertEqual((witness["d_alone"],witness["rest_alone"]),(0,0))
        cancel = shift.contrast([0,-1],[0,1])
        self.assertEqual((cancel["changes"],cancel["d_alone"],cancel["cancelled"]),(0,1,1))
        self.assertIsNone(cancel["first"])

    def test_shiftwise_order_does_not_imply_common_threshold(self):
        data = shift.separation([[0,1]],[[-1,0]])
        self.assertEqual((data["zero_offsets"],data["ordered_offsets"]),(1,2))
        self.assertFalse(data["threshold"])
        self.assertTrue(shift.separation([[3,4],[4,2]],[[1,0],[1,-3]])["threshold"])

    def test_image_changes_only_above_row_26(self):
        rgb = np.arange(800*1280*3,dtype=np.uint8).reshape((800,1280,3))
        data = panel.frame(rgb,1).split(b"\n",3)
        self.assertEqual(data[:3],[b"P6",b"1280 800",b"255"])
        result = np.frombuffer(data[3],np.uint8).reshape(rgb.shape)
        np.testing.assert_array_equal(result[:26,0],rgb[:26,-1])
        np.testing.assert_array_equal(result[:26,1:],rgb[:26,:-1])
        np.testing.assert_array_equal(result[26:],rgb[26:])
        with self.assertRaisesRegex(ValueError,"geometry"):
            panel.frame(rgb,1280)

    def test_preselected_and_diagnostic_arms(self):
        self.assertEqual(panel.controls(dict(first=None)),{1:["one"],640:["half"]})
        self.assertEqual(panel.controls(dict(first=1)),{1:["one","selected"],640:["half"]})
        self.assertEqual(panel.controls(dict(first=2))[2],["selected"])
        items = [dict(issued=[],cue="z",agrees=False,changed_arrivals=42,change=False,flip=True),
                 dict(issued=["b"],cue="p",agrees=False,changed_arrivals=0,change=True,flip=False)]
        self.assertEqual(panel.counts(items),dict(cases=2,changes=1,flips=1,changes_without_flip=1,
                         flips_without_change=1,agrees=0,arrivals=1,different_key=1))

    def test_delayed_copy_and_motor_sufficiency_have_distinct_denominators(self):
        row = dict(task=42,observed=None,flipped="z",agrees=True,sign_correct=False,
                   sufficient=False,solved=True,slow=dict(ties=1),fast=dict(ties=0,quiet=2**86))
        report = rates.summarize([row])
        self.assertEqual([report[k] for k in ("solved","delayed","sufficient","agrees","sign_correct")],
                         [1,1,0,1,0])
