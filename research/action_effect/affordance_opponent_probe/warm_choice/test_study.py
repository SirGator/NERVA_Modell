"""Small checks for matched coverage, hidden resets and two-stage continuation gates."""

from copy import deepcopy
from itertools import product
import unittest

from . import analysis, study
from .. import fixture


class StudyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = fixture.fixtures()

    def test_entry_preserves_both_complete_blocks(self):
        original = self.data[0]["original"]
        for seed in study.SEEDS:
            rounds = study.warm(seed, original)
            for block in (rounds[:84], rounds[84:]):
                self.assertCountEqual(block, product(original[1], fixture.KEYS))
            self.assertEqual(rounds[-1], (original[0], "up"))
            self.assertEqual(original[2][rounds[-1]], (original[0], []))

    def test_silent_step_replacement_rejected(self):
        episode = study.run(study.SEEDS[0], "palette", "uniform", self.data)
        summary, rows = analysis.trajectory(episode, self.data)
        self.assertEqual(summary["states"], 1 + sum(r["new"] for r in rows))
        self.assertLessEqual(summary["returned"], summary["opportunities"])
        damaged = deepcopy(episode)
        stationary = next(r for r in damaged["steps"] if r["before"] == r["after"])
        stationary["key"] = "wait"
        with self.assertRaises(ValueError):
            analysis.trajectory(damaged, self.data)

    def test_returns_reconstructed_from_distinct_following_images(self):
        episode = study.run(study.SEEDS[1], "original", "uniform", self.data)
        summary, _ = analysis.trajectory(episode, self.data)
        edges = self.data[0]["original"][2]
        screens = [episode["steps"][0]["before"]] + [row["after"] for row in episode["steps"]]
        triples = list(zip(screens, screens[1:], screens[2:]))
        self.assertEqual(summary["returned"], sum(a == c and a != b for a, b, c in triples))
        self.assertEqual(summary["opportunities"],
                         sum(a != b and any(edges[b, key][0] == a for key in fixture.KEYS)
                             for a, b, _ in triples))

    def test_full_evidence_requires_coverage_and_effects_in_both_views(self):
        cases = [{"view": view, "seed": seed, "arm": arm, "states": 12 if arm == "gated" else 10,
                  "effective": 24, "returned": 0, "opportunities": 0}
                 for view, seed, arm in product(study.VIEWS, study.SEEDS, study.ARMS)]
        gate, _, totals = analysis.gates(cases)
        self.assertTrue(gate["passed"])
        self.assertTrue(all(r["return_ratio"] is None for r in totals))
        for row in cases:
            if row["arm"] == "uniform" and row["view"] == "palette":
                row["effective"] += 1
        self.assertFalse(analysis.gates(cases)[0]["passed"])
