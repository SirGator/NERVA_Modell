import unittest

from .analysis import judge, path
from .schedule import assignments, choice, request
from .study import ARMS


class TestLinks(unittest.TestCase):
    def test_silence_ties_and_threshold(self):
        for v in ([0] * 4, [0, 3, 2, 1], [9, 9, 2, 1]):
            self.assertEqual(choice(v), -1)
        self.assertEqual(choice([1, 1, 4, 0]), 2)

    def test_only_pairs_and_isolated_cues(self):
        for arm in ARMS:
            job, tags = request(80500, 8500, arm)
            for tag, f in zip(tags, job["frames"], strict=True):
                counts = {t for t, c in f["pulses"]}
                if tag:
                    self.assertLessEqual(counts, {1000})
                    self.assertEqual(bool(f["cut"]), tag[-1] in ("cut", "sham"))
                else:
                    self.assertIn(counts, [set(), {1000, 3000}])
                    self.assertFalse(f["cut"])
            if arm != "learn":
                learn, _ = request(80500, 8500, "learn")
                self.assertEqual(
                    [x for x in job["frames"] if x["probe"]], [x for x in learn["frames"] if x["probe"]]
                )

    def test_wrong_middle_blocks_an_apparently_correct_endpoint(self):
        _groups, maps, _ = assignments(8500)
        q = path(maps, 0, "learn")
        answers = {}
        for k in range(5):
            for start in range(3):
                for v in ("clean", "omit", "cut", "sham"):
                    a = q[start + 1 :] if k else [-1] * 3
                    answers[k, start, q[start], v] = (a, a, set())
        spec = {"arm": "learn"}
        self.assertEqual(judge(spec, maps, answers, 0)["strict"], 1)
        answers[4, 0, 0, "clean"][0][1] = (q[2] + 1) % 4
        self.assertEqual(judge(spec, maps, answers, 0)["strict"], 0)

    def test_shared_sets(self):
        for n in (0, 4, 8):
            groups, _, _ = assignments(8500, n)
            self.assertEqual(len({j for g in groups for sites in g for j in sites}), 256 - 12 * n)
            for row in groups:
                self.assertEqual(len(set.intersection(*(set(g) for g in row))), n)
