import unittest

import numpy as np

from . import contact_spoof as testbed
from .local_pattern import D


class SpoofTest(unittest.TestCase):
    def setUp(self):
        self.a = list(range(64))
        self.b = list(range(64,128))
        self.w = np.zeros(D,np.int16)
        self.w[self.a] = 2
        self.on = self.w > 0

    def trial(self):
        return testbed.recover_cell(self.w,self.on,self.a,self.b)

    def test_one_contradiction_and_passive_control(self):
        before = self.w.copy()
        changed = self.trial()
        self.assertTrue(np.array_equal(before,self.w))
        self.assertTrue(np.array_equal(self.on,before>0))
        self.assertEqual(changed["passive"],[changed["start"]]*4)
        self.assertEqual(changed["aligned"],[changed["start"]]*4)
        t = testbed.summarize([changed])["rules"]
        self.assertEqual(t["base"]["misleading"][0]["neither"],1)
        self.assertEqual(t["provisional"]["misleading"][0]["only_a"],1)
        for data in t.values():
            self.assertEqual(data["misleading"][1]["only_b"],1)
            self.assertEqual(data["repair"][0][0]["only_a"],1)
            self.assertEqual(data["repair"][3][3]["only_a"],1)
            self.assertEqual(data["first"],{"4":1})

    def test_branches_restart_at_each_depth(self):
        for weight in range(1,5):
            self.w[self.a] = weight
            outcome = self.trial()
            for n,branch in enumerate(outcome["repair"],1):
                for j,step in enumerate(branch,1):
                    extra = 64 if n>j else 0
                    self.assertEqual(step["base"][0],64-16*extra)
                    if n>=weight:
                        self.assertEqual(outcome["misleading"][n-1]["base"][1],64)

    def test_no_assumption_of_unique_recovery_for_nearly_identical_inputs(self):
        self.b = self.a[:-1]+[90]
        report = testbed.summarize([self.trial()])["rules"]
        for rule in report.values():
            self.assertEqual(rule["start"]["both"],1)
            self.assertEqual(rule["first"],{"None":1})

    def test_bad_checkpoint_is_rejected(self):
        self.on[2] = False
        with self.assertRaises(ValueError):
            self.trial()
        with self.assertRaises(ValueError):
            testbed.summarize([])
