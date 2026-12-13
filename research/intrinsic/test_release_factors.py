import unittest

import numpy as np
from . import release_factors as check


class FactorsTest(unittest.TestCase):
    def setUp(self):
        self.own = np.zeros((800,1280,3),np.uint8)
        self.other = self.own.copy()
        self.other[90,111] = (255,0,1)
        self.other[91,112] = (0,0,3)
        self.final = self.own.copy()
        self.final[271,200] = (0,77,0)
        self.mask = (self.own!=self.other).any(2)

    def inputs(self):
        return check.views(self.final.tobytes(),self.own.tobytes(),self.other.tobytes(),self.mask)

    def test_only_word_is_constructed(self):
        images,sensors,delta = self.inputs()
        self.assertEqual(images["word"],(self.other+self.final).tobytes())
        self.assertEqual(images["clear"],self.own.tobytes())
        self.assertEqual(sensors["other"],(self.other//5).tobytes())
        self.assertEqual(delta["rgb"]["word"]["pixels"],2)
        self.assertEqual(delta["sensor"]["word"]["pixels"],1)
        self.assertEqual(delta["sensor"]["terminal"]["x"],[200,200])

    def test_reject_other_changes(self):
        self.other[400,20,0]=99
        with self.assertRaises(ValueError):
            self.inputs()
        self.other[400,20,0]=0
        self.final[34,17,0]=1
        with self.assertRaises(ValueError):
            self.inputs()

    def test_score_visible_word_and_keep_pauses_separate(self):
        for task in check.q.lab.TASKS:
            same = "l" if task%2==0 else "p"
            for branch in check.BRANCHES:
                self.assertEqual(check.selection(task,branch,[same])["aligned"],branch in ("same","clear"))
                self.assertIsNone(check.selection(task,branch,[])["aligned"])


if __name__=="__main__":
    unittest.main()
