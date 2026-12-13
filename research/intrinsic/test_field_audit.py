"""H227. Unchanged active fields survive a spatially shifted second action."""
import unittest
import numpy as np
from .field_audit import Persistent


class FieldTest(unittest.TestCase):
    def setUp(self):
        self.base = np.array([[0,1,1]],np.uint64)
        self.effect = np.array([[2,3,1]],np.uint64)
        self.change = np.array([[2,3,4]],np.uint64)
        self.net = Persistent(self.base)
        self.net.advance(self.effect,True,True)
        self.net.trace.quiet = True

    def test_partial_confirmation_cannot_release(self):
        self.net.advance(self.effect,False,False)
        grid,s = self.net.advance(self.change,True,False)
        self.assertTrue(s["surprise"])
        self.assertEqual(s["active"],0)
        np.testing.assert_array_equal(grid,self.change)
        self.assertEqual(self.net.snapshot()["marks"]["0"],[0,0,False])

    def test_persistent_mature_and_local_release(self):
        for _ in range(2):
            _,s = self.net.advance(self.effect,False,False)
            self.assertEqual(s["active"],0)
        self.assertEqual(s["mature"],2)
        grid,s = self.net.advance(self.change,True,False)
        self.assertEqual(s["active"],2)
        np.testing.assert_array_equal(grid,[[0,1,4]])
        self.net.trace.quiet = False
        moved = np.array([[2,8,4]],np.uint64)
        grid,s = self.net.advance(moved,True,True)
        np.testing.assert_array_equal(grid,[[0,8,4]])
        self.assertEqual(self.net.snapshot()["marks"],{"0":[0,2,True],"1":[1,0,False]})
        grid,s = self.net.advance(self.base,True,False)
        self.assertEqual((s["active"],s["marked"]),(0,0))
        np.testing.assert_array_equal(grid,self.base)

    def test_no_external_release_at_changed_location(self):
        for _ in range(2):
            self.net.advance(self.effect,False,False)
        partial = self.effect.copy()
        partial[0,0] = 9
        grid,s = self.net.advance(partial,True,False)
        self.assertTrue(s["surprise"])
        self.assertEqual(s["active"],1)
        np.testing.assert_array_equal(grid,[[9,1,1]])
