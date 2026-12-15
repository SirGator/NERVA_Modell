"""Small schedule and scoring witnesses independent of the empirical runs."""

import unittest
from collections import Counter

from .analysis import regions, score
from .schedule import LEVELS, design, request


def example(geometry, k):
    return {
        "id": "test",
        "series": "screen",
        "seed": 82000,
        "family": 8200,
        "k": k,
        "geometry": geometry,
        "plus": 37,
        "arm": "ref",
    }


class TestOverlap(unittest.TestCase):
    def test_equal_charge_and_exclusive_budget(self):
        scores = dict.fromkeys([*map(str, LEVELS), "local"], 37)
        for s in design("screen", scores):
            if (s["seed"], s["family"]) != (82101, 8211):
                continue
            spec, tags = request(s)
            self.assertEqual(set(spec), {"seed", "frames", "settings", "plastic"})
            self.assertEqual(len(tags), 206 + 185)
            unique, shared, _ = regions(s)
            for i, (group, common) in enumerate(zip(unique, shared, strict=True)):
                if s["geometry"] == "eight":
                    self.assertEqual(len(group[0]), 8)
                if s["geometry"] == "x" and i:
                    self.assertEqual(len(group[0]), 16)
                self.assertEqual(len(set.union(*group)), 4 * len(group[0]))
                self.assertFalse(set.union(*group).intersection(common))
            for f, t in zip(spec["frames"], tags, strict=True):
                inputs = Counter(time for time, _ in f["pulses"])
                self.assertFalse(f["cut"])
                if f["pulses"]:
                    self.assertEqual(set(inputs), {1000} if t else {1000, 3000})
                    need = 19.2 if t and t[-1] != "clean" else 25.6
                    for n in inputs.values():
                        self.assertAlmostEqual(n * f["amplitude"], need)
            self.assertEqual(len(spec["frames"]), 391)

    def test_information_boundary(self):
        for k in LEVELS:
            job, tags = request(example("all", k))
            for v, limit in [("clean", 16), ("omit", 12), ("spread", 16)]:
                pulses = {
                    tuple(f["pulses"])
                    for f, t in zip(job["frames"], tags, strict=True)
                    if t and t[:2] == (4, 0) and t[-1] == v
                }
                self.assertEqual(len(pulses), 1 if k >= limit else 4)
        self.assertEqual(request(example("all", 8)), request(example("eight", 8)))
        self.assertEqual(request(example("all", 4)), request(example("twelve", 4)))

    def test_strict_requires_retention_and_multiple_exclusive_targets(self):
        groups = [[15 << (16 * b + 4 * i) for i in range(4)] for b in range(4)]
        maps = [list(range(4))] * 3
        data = {
            (step, start, 0, v): [groups[b][0] if b <= step else 0 for b in range(start + 1, 4)]
            for step in range(5)
            for start in range(3)
            for v in ("clean", "omit", "spread")
        }

        def read():
            return score(example("all", 12), groups, maps, data, 0)

        self.assertEqual(read()["strict"], 1)
        data[3, 1, 0, "omit"][0] = groups[2][0] | groups[2][1]
        self.assertEqual((read()["strict"], read()["clean"], read()["relative"]), (0, 1, 1))
        data[3, 1, 0, "omit"][0] = groups[2][0]
        data[4, 0, 0, "clean"][2] = 1 << 48
        self.assertEqual((read()["strict"], read()["clean"], read()["relative"]), (0, 0, 1))
        data[4, 0, 0, "clean"][2] = 0
        self.assertEqual(read()["relative"], 0)
