from collections import Counter
from unittest import TestCase

from .order_calibration import cases as designs
from .order_task import (
    DIRECTIONS,
    NOVEL,
    PAIRS,
    TRAIN,
    VIEWS,
    action,
    adjacent,
    build,
    item,
    single_frame_ceiling,
)


class TemporalOrder(TestCase):
    def setUp(self):
        self.spec = designs()["circle-1200-35"]

    def test_exact_balance_and_controls(self):
        for v in VIEWS:
            first, last = Counter(), Counter()
            for i in range(len(PAIRS)):
                a, b = [item(self.spec, v, i, d, "ordered") for d in DIRECTIONS]
                self.assertEqual(len(a["cue"]), 24)
                self.assertEqual(len(b["cue"]), 24)
                self.assertTrue(a["second"] and b["second"])
                self.assertFalse(set(a["cue"]) & set(a["second"]))
                self.assertEqual(
                    sorted([*a["cue"], *a["second"]]), sorted([*b["cue"], *b["second"]])
                )
                self.assertEqual(len(a["second"]), len(b["second"]))
                for d in DIRECTIONS:
                    q = item(self.spec, v, i, d, "first")
                    r = item(self.spec, v, i, d, "last")
                    first[q["cue"], d] += 1
                    last[r["second"], d] += 1
                    self.assertEqual(item(self.spec, v, i, d, "flat")["after"], 0)
                    self.assertEqual(q["cue"], (a, b)[d]["cue"])
                    self.assertEqual(r["second"], (b, a)[d]["cue"])
            for counter in (first, last):
                self.assertEqual(len(counter), 8)
                self.assertEqual(set(counter.values()), {1})

    def test_no_future_or_target_channels(self):
        left, right = [build(29048, w, self.spec) for w in (0, 1)]
        self.assertEqual(len(left["lessons"]), 72)
        self.assertEqual(left["probes"], right["probes"])
        self.assertEqual(len(left["probes"]), 193)
        self.assertTrue(all(set(q) <= {"cue", "second", "after"} for q in left["probes"]))
        for a, b in zip(left["lessons"], right["lessons"], strict=True):
            self.assertNotEqual(a["effect"], b["effect"])
            self.assertEqual(a | {"effect": b["effect"]}, b)
            self.assertLess(a["after"], left["settings"]["interval"])
        self.assertTrue(set(TRAIN).isdisjoint(NOVEL))
        for i in range(4):
            self.assertEqual(action(29048, 0, self.spec, i, 1), action(29048, 1, self.spec, i, 0))
        with self.assertRaises(ValueError):
            item(self.spec | {"delay": 0}, "base", 0, 0, "ordered")

    def test_used_late_subset_exposes_pair_identity_in_original_encoding(self):
        for view in VIEWS:
            self.assertEqual(
                single_frame_ceiling(self.spec, view),
                {"first": 0.5, "late": 1.0, "union": 0.5, "counts": 0.5},
            )

    def test_complete_reversal_preserves_each_image_and_removes_single_frame_cue(self):
        spec = self.spec | {"full_frames": True}
        for view in VIEWS:
            self.assertEqual(set(single_frame_ceiling(spec, view).values()), {0.5})
            for i in range(len(PAIRS)):
                a, b = [item(spec, view, i, d, "ordered") for d in DIRECTIONS]
                self.assertEqual(a["cue"], b["second"])
                self.assertEqual(len(a["second"]), 24)
                self.assertEqual(b["cue"], a["second"])
                self.assertEqual(item(spec, view, i, 0, "last"), item(spec, view, i, 0, "late"))
                c = item(spec, view, i, 0, "sorted")
                self.assertEqual(c, item(spec, view, i, 1, "sorted"))
                self.assertEqual(len(c["cue"]), len(c["second"]))
                self.assertEqual(Counter(a["cue"] + a["second"]), Counter(c["cue"] + c["second"]))
        self.assertEqual(build(29001, 1, spec)["settings"]["eye_refractory"], 300)
        with self.assertRaises(ValueError):
            item(self.spec, "base", 0, 0, "sorted")

    def test_adjacent_requires_two_roles_of_the_same_image(self):
        from itertools import product

        keys = list(product((0, 1), ["base"], range(4), DIRECTIONS))
        correct = dict.fromkeys(keys, True)
        self.assertEqual(adjacent(correct, ["base"]), 1)
        correct[1, "base", 0, 1] = False
        self.assertEqual(adjacent(correct, ["base"]), 0.5)
        for port in (0, 1):
            for choices in product(DIRECTIONS, repeat=4):
                hits = {(w, v, i, d): choices[PAIRS[i][d ^ port]] == d for w, v, i, d in keys}
                self.assertEqual(adjacent(hits, ["base"]), 0)
