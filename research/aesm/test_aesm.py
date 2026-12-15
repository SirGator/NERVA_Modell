"""Small adversarial schedules and set identities independent of the simulator results."""

import unittest
from itertools import product

import numpy as np

from . import study
from .analysis import acquisition, ratio_ci


class AesmReadout(unittest.TestCase):
    def test_strict_identity_and_robustness(self):
        hits = {
            (stage, test, i): set() for stage, test, i in product(study.FRAMES, ("clean", "omit"), (0, 1))
        }
        for i in study.FRAMES[1:]:
            hits[i, "clean", 0] = {2, 7}
        for i in study.FRAMES[3:]:
            hits[i, "clean", 1] = {3}
        hits["interference", "omit", 0] = {2}
        hits["interference", "omit", 1] = {3}
        measures, _ = acquisition(hits)
        self.assertEqual((measures["new_a"], measures["held_a"], measures["robust_a"]), (2, 2, 1))
        self.assertEqual(measures["robust_joint"], 1)
        hits["quiet", "clean", 0] = {4, 7}
        measures, _ = acquisition(hits)
        self.assertEqual((measures["held_a"], measures["robust_joint"]), (1, 0))
        hits["pre", "clean", 1] = {7}
        self.assertEqual(acquisition(hits)[0]["new_a"], 1)
        hits["early", "clean", 0].add(3)
        self.assertEqual(acquisition(hits)[0]["new_b"], 0)

    def test_stillness_is_undefined_retention(self):
        empty = np.zeros((6, 3))
        self.assertEqual(ratio_ci(empty, empty), (None, None, None, 4000))

    def test_paired_protocol(self):
        sizes = {"confirm": 1188, "repeat": 1188, "debian": 312, "morph": 144}
        all_ids = set()
        bank = study.lab.load(study.BANK)
        for group, size in sizes.items():
            designs = study.design(group)
            self.assertEqual(len(designs), size)
            for s in designs:
                self.assertNotIn(s["id"], all_ids)
                all_ids.add(s["id"])
                req, tags = study.request(s, bank)
                live = [f for f in req["frames"] if not f["probe"]]
                self.assertEqual(len(live), 50)
                self.assertEqual(sum(f["drive"] for f in live), 0 if s["arm"] == "no_drive" else 40)
                self.assertEqual(len(req["ports"]), s["n"] // 4)
                self.assertEqual(len(tags), 76 if group == "debian" else 74)
                self.assertEqual(live[0]["first"] == live[18]["first"], s["arm"] == "again")
                self.assertTrue(all(f["gap"] == 0 for f in live[-8:]))
                self.assertTrue(all(not f["drive"] for f in req["frames"] if f["probe"]))

    def test_unequal_denominators(self):
        a, b = np.array([[1.0, 0.0], [0.0, 0.0]]), np.array([[2.0, 0.0], [1.0, 0.0]])
        point, lo, hi, miss = ratio_ci(a, b)
        self.assertAlmostEqual(point, 1 / 3)
        self.assertTrue(0 < miss < 4000)
        self.assertLessEqual(lo, point)
        self.assertGreaterEqual(hi, point)
