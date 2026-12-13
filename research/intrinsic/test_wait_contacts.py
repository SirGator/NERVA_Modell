from itertools import combinations,product
import unittest

import numpy as np
from . import wait_contacts as w


class WaitContacts(unittest.TestCase):
    def test_selectivity(self):
        for terms,fired in (([-7,1],False),([-3,3],True),([-1,4],True)):
            self.assertIsNone(w.trace(np.array(terms),fired))
        m, = w.marks(np.array([[-5,1,1],[-1,-1,2],[-3,1,-1]]),[1,2])
        self.assertEqual((m["port"],m["contacts"],m["minimum"],m["single"]),(2,[0,2],1,1))

    def test_exact_minimum_with_ties(self):
        for values in product((-6,-3,0,2,3),repeat=4):
            if sum(values)>=0:
                continue
            m = w.trace(np.array(values),True)
            costs = [sum(values)-sum(values[i] for i in group)
                     for group in combinations(range(4),m["minimum"]-1)]
            self.assertLess(max(costs),0)
            self.assertEqual(m["before"],max(costs))
            self.assertGreaterEqual(m["after"],0)
            self.assertEqual(m["single"],sum(v<=sum(values) for v in values))
            self.assertLessEqual(m["weak"],m["after"])

    def test_already_emitted_key_is_not_a_pause(self):
        # Removing the early negative rate can leave a later winning key unchanged.
        probe = dict(profiles=[8,0],fired=[[],[0],[],[],[]],observed="d",
                     ranks=[[(0,0,0)]*32,[(1,-1,1)]*32])
        event = dict(slot=1,port=0)
        self.assertEqual(w.motor("H192",probe,[event],4),("d","d"))
        probe["ranks"][0][0] = (2,-1,1)
        self.assertEqual(w.motor("H192",probe,[event],4),("d","a"))
        self.assertEqual(probe["profiles"],[8,0])
        with self.assertRaises(ValueError):
            w.motor("H192",probe,[event,event],4)
