"""Small counterexamples and exact contact tests for H247."""
import unittest
import numpy as np
from .order_contacts import Contacts, inputs, interval


class ContactTests(unittest.TestCase):
    def test_local_indices_cannot_collide_across_rasters(self):
        a = np.zeros((1,129), np.uint64)
        a[0,0], a[0,-1] = 2**64-1, 2
        b = a.copy()
        b[0,-1] = 3
        self.assertNotEqual(inputs(a,"right128"), inputs(b,"right128"))
        self.assertEqual(inputs(a,"right128"), {((2**64-1)<<64)|2})
        self.assertNotEqual(inputs(a,"right128"), inputs(a[:,::-1],"right128"))
        self.assertEqual(inputs(a,"either128"), inputs(a[:,::-1],"either128"))

    def test_second_occurrence_is_separate_and_saturates(self):
        a = np.array([[0,1,1]],np.uint64)
        b = np.array([[0,0,1]],np.uint64)
        self.assertEqual(inputs(a,"single"), inputs(b,"single"))
        self.assertNotEqual(inputs(a,"twice"), inputs(b,"twice"))
        self.assertEqual(inputs(a,"twice"), inputs(np.array([[0,1,1,1]],np.uint64),"twice"))

    def test_activation_and_required_membership(self):
        m = Contacts()
        m.observe({1,2,3}, [0])
        m.snapshot()
        self.assertEqual(m.thresholds({1,2,3}), {})
        m.observe({1,2,4}, [0])
        m.observe({1,2,3,4,5}, [])
        m.observe({5}, [])
        m.snapshot()
        self.assertEqual(m.thresholds({1,2}), {"a":0})
        self.assertEqual(m.thresholds({1}), {"a":1})
        self.assertEqual(m.thresholds({1,2,3,4,5}), {"a":3})
        self.assertEqual(m.thresholds({5}), {})

    def test_common_tolerance_is_strict_below_competition(self):
        self.assertEqual(interval([("a",{"a":2,"b":9}), (None,{"a":8})]), [2,7])
        self.assertIsNone(interval([("a",{"a":8}), (None,{"a":8})]))
        self.assertIsNone(interval([("n",{"a":0})]))
        self.assertEqual(interval([(None,{})]), [0,None])
