"""Small exact checks for the external analysis."""

import unittest
from collections import defaultdict
from copy import deepcopy
from fractions import Fraction
from itertools import product
from statistics import mean

from . import endpoints as e
from .ceiling import diagnosis
from .exploration import cover, expected
from .study import design


def fixture():
    # 40 ticks. First two channels are acquired before half, third only later.
    ports = [list(range(16 * i, 16 * i + 16)) for i in range(7)]
    windows = [
        {
            "sec": i + 1,
            "actions": [(i // 2) * 2, j] + [-1] * 8,
            "effects": [-1, (i // 2) * 2, j] + [-1] * 7,
            "restored": 0,
            "silent": 0,
            "saturated": 0,
            "active": 16,
            "spikes": 21,
            "changes": 3,
            "limited": 1,
            "hash": i,
            "edges": 16048,
            "growth": 0,
            "stable": 1,
        }
        for i, j in enumerate([1, 1, 1, 1])
    ]
    probes = []
    for i, correct in enumerate([[], [0], [0, 1], [0, 1], [0, 1, 2]]):
        probes.append(
            {
                "sec": i,
                "visual": ports,
                "perturbed": [g[:8] for g in ports],
                "motor": [g[:4] if k in correct else [] for k, g in enumerate(ports)],
                "cut": [[] for _ in ports],
            }
        )
    return {
        "n": 256,
        "arm": "joint",
        "windows": windows,
        "probes": probes,
        "ports": ports,
        "seconds": 4,
        "state": 123,
    }


class EndpointTests(unittest.TestCase):
    def score(self, r):
        return e.session(r, {}, defaultdict(list))

    def test_pending_action_is_unobserved(self):
        r = fixture()
        for w in r["windows"][2:]:
            w["actions"] = [-1] * 10
            w["effects"] = [-1] * 10
        r["windows"][-1]["actions"][-1] = 2
        self.assertEqual(self.score(r)["fresh"], 0)
        r["windows"][-1]["effects"][-1] = 2
        with self.assertRaises(ValueError):
            self.score(r)

    def test_action_and_response_across_seconds(self):
        r = fixture()
        r["windows"][0]["actions"][-1] = 3
        r["windows"][1]["effects"][0] = 3
        rows = defaultdict(list)
        e.session(r, {}, rows)
        observed = [q["exposures"] for q in rows["trials.csv.gz"] if q["channel"] == 3]
        self.assertEqual(observed, [0, 0, 1, 1, 1])

    def test_exploratory_coverage(self):
        self.assertIsNone(cover([1] * 20))
        self.assertEqual(cover([0, 0, 1, 2, 3, 4, 5, 6]), 8)
        self.assertAlmostEqual(expected(3), mean(len(set(x)) for x in product(range(7), repeat=3)))

    def test_ceiling_not_confused_with_retention(self):
        r = fixture()
        row = self.score(r)
        tally = diagnosis(r, {}, row, {"diverse": 0, "together": 0})
        self.assertEqual(
            (tally["unrecognized"], tally["still_possible"], tally["fresh"]), (5, 1, 1)
        )
        self.assertEqual(tally["with_fresh"], 1)
        self.assertEqual(tally["all_criteria"], 0)

    def test_strict_similarity(self):
        templates = [{2}, {1, 2, 3, 4}]
        self.assertEqual(e.visual({1, 2}, templates, 0), (Fraction(1, 2), Fraction(1, 2), 0))
        self.assertEqual(e.visual(set(), [set(), set()], 0)[-1], 0)
        self.assertEqual(e.visual({2}, templates, 0)[-1], 1)

    def test_strict_motor(self):
        a, b = set(range(4)), set(range(4, 8))
        self.assertEqual(e.motor(a | b, [a, b], 0)[2], 0)
        self.assertEqual(e.motor(a - {0}, [a, b], 0)[2], 0)
        self.assertEqual(e.motor(a, [a, b], 0)[2], 1)

    def test_no_overwriting_by_substitution(self):
        r = fixture()
        self.assertEqual(self.score(r)["motor_pass"], 1)
        self.assertEqual(self.score(r)["visual_transfer"], 7)
        r["probes"][3]["motor"][1] = []
        r["probes"][3]["motor"][2] = r["ports"][2][:4]
        self.assertEqual(self.score(r)["retained"], 1)
        self.assertEqual(self.score(r)["motor_pass"], 0)

    def test_preexisting_and_unexecuted(self):
        r = fixture()
        r["probes"][0]["motor"][1] = r["ports"][1][:4]
        self.assertEqual(self.score(r)["learned"], 1)
        r = fixture()
        for w in r["windows"][2:]:
            w["actions"] = [-1] * 10
            w["effects"] = [-1] * 10
        self.assertEqual(self.score(r)["fresh"], 0)
        self.assertEqual(self.score(r)["motor_pass"], 0)

    def test_half_and_end_not_substituted(self):
        r = fixture()
        r["probes"][4]["visual"] = list(reversed(r["ports"]))
        s = self.score(r)
        self.assertEqual(s["visual_end"], 1)
        self.assertEqual(s["visual_transfer"], 7)
        self.assertEqual(s["visual_pass"], 0)

    def test_activity_gate_checks_each_quarter(self):
        w = deepcopy(fixture()["windows"])
        w[0].update(silent=2, saturated=1)
        self.assertEqual(e.stability(w)["stable_activity"], 1)
        w[0]["silent"] = 3
        self.assertEqual(e.stability(w)["stable_activity"], 0)
        w = [{"silent": 0, "saturated": 0} for _ in range(60)]
        w[0]["silent"] = 10
        self.assertEqual(e.stability(w)["stable_activity"], 0)

    def test_overlap_in_random_pairs(self):
        for n in (3, 4):
            observed = mean(e.diversity(seq)[1] for seq in product(range(7), repeat=n))
            self.assertEqual(e.iid_reference(n), observed)
        self.assertEqual(e.matched([1, 2, 3], [2])["diverse"], 0)
        self.assertEqual(e.matched([1, 2, 1, 2, 3, 4], [1, 1, 1, 1])["types"], 2)

    def test_malformed_record(self):
        r = fixture()
        r["arm"] = "frozen"
        with self.assertRaises(ValueError):
            self.score(r)
        r = fixture()
        r["windows"][2]["actions"][0] = 7
        with self.assertRaises(ValueError):
            self.score(r)

    def test_disjoint_design(self):
        self.assertEqual(len(design("one")), 72)
        a, b = design("one"), design("two")
        for field in ("seed", "family"):
            self.assertTrue({r[field] for r in a.values()}.isdisjoint(r[field] for r in b.values()))
        self.assertEqual({r["seconds"] for r in design("ten").values()}, {600})


if __name__ == "__main__":
    unittest.main()
