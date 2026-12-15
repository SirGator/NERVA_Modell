import unittest

from link_learning.schedule import request as original
from neural_scaling.runner import digest

from .analysis import winner
from .study import SERIES, configs, design, request


class Survey(unittest.TestCase):
    def test_denominators(self):
        names = [s["id"] for group in SERIES for s in design(group)]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(len(names), 1587)
        for group in ("one", "two"):
            self.assertEqual(len(list(design(group))), 448)
        variants = list(configs("screen"))
        for role in ("grid", "matched", "quarter", "budget", "fixed64", "fixed25"):
            cells = [s for s in variants if role in s["roles"].split("+")]
            self.assertEqual(len(cells), 35 if role in ("grid", "matched") else 6)
            for s in cells:
                n, m = s["n"], s["m"]
                self.assertLessEqual(m, n * (n - 1))
                if role == "budget":
                    self.assertEqual(m, 8192)
                if role in ("quarter", "fixed25"):
                    self.assertEqual(m * 4, n * (n - 1))
                if role.startswith("fixed"):
                    self.assertEqual(s["width"], 8)

    def test_reference_and_cues(self):
        for s in design("reference"):
            job, tags, *_ = request(s)
            old, t = original(s["seed"], s["family"], s["arm"])
            self.assertEqual(t, tags)
            self.assertEqual(digest(old), digest({k: job[k] for k in old}))
        for spec in configs("screen"):
            job, tags, sites, _ = request(dict(**spec, seed=81001, family=8151))
            self.assertEqual(len(job["frames"]), 339)
            for f, t in zip(job["frames"], tags, strict=True):
                if not t:
                    continue
                _, b, i, view = t
                expected = sites[b][i][spec["width"] // 4 if view == "omit" else 0 :]
                self.assertEqual(f["pulses"], [] if view == "empty" else [(1000, j) for j in expected])
                self.assertEqual(set(f), {"probe", "pulses", "cut"})

    def test_silence_tie_and_quorum(self):
        for w in (8, 12, 16, 20, 24, 32):
            q = w // 4
            self.assertEqual(winner([0] * 4, w), -1)
            self.assertEqual(winner([q, q, 0, 0], w), -1)
            self.assertEqual(winner([1, q - 1, 0, 0], w), -1)
            self.assertEqual(winner([0, q, 1, 0], w), 1)
