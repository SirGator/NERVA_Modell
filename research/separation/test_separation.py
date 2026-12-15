import unittest

from .analysis import identities, overlap
from .study import design, request, spec


class Separation(unittest.TestCase):
    def test_empty_and_one_sided_do_not_pass(self):
        for a, b in [(0, 0), (0, 11), (5, 0)]:
            row = overlap(a, b)
            self.assertEqual((row["valid"], row["separation"]), (0, 0))
        self.assertIsNone(overlap(0, 0)["jaccard"])
        self.assertEqual(overlap(2, 0)["jaccard"], 0)
        self.assertEqual(overlap(0b101, 0b110)["separation"], 2 / 3)
        self.assertEqual(overlap(7, 7)["separation"], 0)
        self.assertEqual(overlap(1 << 511, 1 << 400)["separation"], 1)

    def test_retention_uses_identical_cells(self):
        h = {
            "pre": (1, 0),
            "early": (3, 0),
            "rest": (3, 0),
            "post": (3, 12),
            "quiet": (3, 8),
            "interference": (3, 12),
            "omit": (3, 4),
            "before_c": (0, 0),
            "after_c": (2, 0),
            "after_ab": (3, 12),
        }
        result = identities(h)
        self.assertEqual(result["new_a"], 2)
        self.assertEqual(result["new_b"], 12)
        self.assertEqual(result["held_b"], 8)
        self.assertEqual(result["robust_b"], 0)
        self.assertEqual(result["new_c"], 2)
        self.assertEqual(result["distinct_c"], 0)

    def test_dose_and_collision_controls(self):
        for k in (0, 16, 24, 32):
            job, tags = request(spec("one", 79001, 7911, "fixed", 256, k))
            a, b = job["frames"][:2]
            self.assertEqual(len(a["pulses"]), 64)
            self.assertEqual(len({j for j, t in a["pulses"]}), 64 - k)
            self.assertEqual(a == b, k == 32)
            self.assertEqual(len(job["frames"]), len(tags))

    def test_arms_and_clocks(self):
        jobs = list(design("pilot"))
        self.assertEqual(len({s["id"] for s in jobs}), 53)
        for arm, count in (("slow_both", 4), ("slow_gate", 4), ("near_fixed_29", 16), ("lateral", 0)):
            j, tags = request(spec("one", 79001, 7911, arm))
            gates = [label for f, label in zip(j["frames"], tags, strict=True) if f["gate"]]
            self.assertEqual(gates, [("learn_b", "train")] * count)
            for f in j["frames"]:
                self.assertFalse(f["probe"] and (f["gate"] or f["drive"]))
        for arm in ("lateral", "lateral_frozen", "lateral_again", "random"):
            job, _ = request(spec("one", 79001, 7911, arm))
            self.assertEqual(len(job["setup"]["ports"]), 64)
            self.assertNotIn("arm", job["setup"])
