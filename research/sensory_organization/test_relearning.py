from collections import Counter
from itertools import product
from unittest import TestCase

from .relearning import (
    BRANCHES,
    HISTORIES,
    START,
    WORLDS,
    bank,
    build,
    fixed_bit,
    reserve,
    roles,
    specifications,
)
from .savings import HORIZON, wait


class Savings(TestCase):
    def test_wait_counts_first_of_two_successes_and_censors_late_singletons(self):
        self.assertEqual(wait([2, 2, 1, 1, 1, 0, 0]), 0)
        self.assertEqual(wait([1, 2, 0, 2, 2, 2, 2]), 18)
        self.assertEqual(wait([0, 2, 1, 1, 1, 2, 2]), HORIZON)
        self.assertIsNone(wait([0, 2, 1, 0, 2, 0, 2]))
        with self.assertRaises(ValueError):
            wait([2, 2])
        with self.assertRaises(ValueError):
            wait([1, 2, 0, 2, 2, 3, 2])

    def test_matched_histories_and_new_mapping(self):
        for seed, swap, w in product((29802, 29806), (0, 1), WORLDS):

            def job(h, k, v=w, seed=seed, swap=swap):
                return build(
                    seed, v, {"history": h, "branch": k, "swap": swap, "persistence": True}
                )

            for k in BRANCHES:
                baseline = job("fresh", k)
                for h in HISTORIES:
                    a = job(h, k)
                    n = START[h]
                    self.assertEqual(a["lessons"][n:], baseline["lessons"])
                    self.assertEqual(a["probes"], baseline["probes"])
                    self.assertEqual(a["layout"], baseline["layout"])
                    self.assertEqual(a["settings"], baseline["settings"])
                    self.assertEqual(a["at"][-1], n + 48)
                    if n == 72:
                        self.assertEqual(a["at"][:5], [0, 30, 36, 66, 72])
                        self.assertEqual(a["lessons"][36:72], job("b", k)["lessons"][:36])
                    if k == "other" or h != "ab":
                        self.assertEqual(a["lessons"][:n], job(h, k, w ^ 1)["lessons"][:n])
                    self.assertTrue(all(set(q) == {"cue"} for q in a["probes"]))
                self.assertEqual(
                    job("ab", "other")["lessons"][:72],
                    job("ab", "repeat", (w & 2) + fixed_bit(seed, swap))["lessons"][:72],
                )

    def test_disjoint_views_and_balanced_practice(self):
        for s in range(29800, 29812):
            for spec in specifications().values():
                job = build(s, 0, spec)
                by_role = roles(s, spec["swap"])
                self.assertEqual(len(set("".join(by_role.values()))), 8)
                n = START[spec["history"]]
                block = job["lessons"][n : n + 36]
                self.assertEqual(sorted(Counter(v["effect"] for v in block).values()), [18, 18])
                if spec["branch"] == "new":
                    novel = {bank("still")[reserve(s), key] for key in by_role["a"]}
                    self.assertEqual({q["cue"] for q in block}, novel)
                    self.assertFalse(novel.intersection(q["cue"] for q in job["lessons"][:n]))
                if spec["branch"] == "other":
                    self.assertFalse(
                        {q["cue"] for q in block}.intersection(q["cue"] for q in job["lessons"][:n])
                    )
