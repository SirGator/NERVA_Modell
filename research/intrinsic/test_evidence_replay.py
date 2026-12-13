import unittest

import numpy as np

from . import evidence_replay as e


class EvidenceTests(unittest.TestCase):
    def test_silent_copy_keeps_weight_and_inhibition(self):
        model = e.Guarded()
        model.step(list(range(8)),0)
        old = model.w.copy()
        for _ in range(5):
            sample = e.optical.observe(model,[],0)
            self.assertEqual(sample["drive"][0],-256)
            self.assertIsNone(sample["confirmed"])
            self.assertEqual(sample["up"]+sample["down"],0)
        self.assertTrue(np.array_equal(model.w,old))
        self.assertEqual(e.optical.observe(model,list(range(8)),None)["fired"],[0])

    def test_either_polarity_allows_learning_and_can_replace(self):
        model = e.Guarded()
        a,b = list(range(1,9)),list(range(513,521))
        for _ in range(4):
            model.step(a,2)
        for _ in range(4):
            model.step(b,2)
        self.assertEqual(np.flatnonzero(model.on[2]).tolist(),b)
        self.assertFalse(model.on[1].any())

    def test_no_behavioral_credit_after_a_change(self):
        changed = dict(actual=["a"],alternate=[],free=True)
        blocked = dict(actual=[],alternate=["c"],free=False)
        self.assertTrue(e.comparison(True,[blocked])["complete"])
        self.assertFalse(e.comparison(False,[blocked])["complete"])
        result = e.comparison(True,[blocked,changed])
        self.assertEqual(result["first"],changed)
        self.assertEqual(result["changed_blocked"],1)
        self.assertFalse(result["complete"])
        self.assertIsNone(e.comparison(False,[changed])["first"])
