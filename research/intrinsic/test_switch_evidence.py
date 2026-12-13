import unittest
import numpy as np
from . import switch_evidence as switch


class SwitchTests(unittest.TestCase):
    def test_integer_threshold_has_asymmetric_equality(self):
        for drive in range(-2500,2499):
            count = switch.distance(drive)
            delta = -16 if drive>=8 else 16
            self.assertEqual(drive>=8,drive+delta*(count-1)>=8)
            self.assertNotEqual(drive>=8,drive+delta*count>=8)

    def test_one_missing_contact_permits_and_prevents_spikes(self):
        w = np.zeros((29,1024),np.int16)
        w[0,:137] = 1
        on = w>0
        on[0,136] = False
        for n,b,a in ((136,-8,8),(137,9,-7)):
            base,live,flips = switch.effect(w,on,list(range(n)),0)
            self.assertEqual((base["drive"][0],live["drive"][0]),(b,a))
            self.assertEqual((flips["a"]["to_base"],flips["a"]["to_live"]),(1,1))
        w[0,136] = 2
        with self.assertRaises(ValueError):
            switch.effect(w,on,[],None)
