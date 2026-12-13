"""Small input controls for loss of source discriminability across stages."""
import unittest
import numpy as np
from . import need_projection as p
from .anticipate import Anticipation


class NeedProjectionTests(unittest.TestCase):
    def setUp(self):
        self.layer = Anticipation()
        for _ in range(2):
            self.layer.learn([(0,3)], [0])

    def compare(self,a,b):
        return p.compare(*(p.pathway(np.array([x],dtype=np.uint64),self.layer) for x in (a,b)))

    def test_pooling_loses_location(self):
        diff = self.compare([3,5,3],[5,3,5])
        self.assertEqual(diff["pooled"],0)
        self.assertEqual(diff["known"],0)
        self.assertEqual(diff["excitation"],0)

    def test_different_novel_patterns_same_known_inputs(self):
        diff = self.compare([3,4],[3,5])
        self.assertEqual(diff["pooled"],2)
        self.assertEqual(diff["known"],0)
        self.assertEqual(diff["familiar"],[1,1])

    def test_different_learned_patterns_can_change_output(self):
        diff = self.compare([3],[5])
        self.assertEqual(diff["known"],1)
        self.assertEqual(diff["excitation"],1)
        self.assertNotEqual(*diff["fired"])

    def test_counts_are_top_left_field_coordinates(self):
        a = np.zeros((793,1273),dtype=np.uint64)
        b = a.copy()
        b[0,0] = b[257,223] = b[320,1031] = b[321,223] = 4
        self.assertEqual(p.differences(a,b),dict(total=4,panel=1,terminal=2))
