"""Paired acquisition, independent criteria and the distinction between early and late votes."""

from itertools import product
import unittest

from . import analysis, study
from .. import fixture


class StudyTests(unittest.TestCase):
    def test_equal_input_vary_only_channel_of_early_motor_excitation(self):
        data = fixture.fixtures()
        for seed, pair in product(study.SEEDS, study.base.centers(data)):
            gated = dict(study.requests(seed, pair, "gated", data))
            direct = dict(study.requests(seed, pair, "direct", data))
            before = direct.pop("init")
            self.assertEqual(gated.pop("init"), before | {"early_vote_requires_forecast": True})
            self.assertFalse(before["early_vote_requires_forecast"])
            self.assertEqual(gated, direct)

    def test_gates_keep_the_third_exit_issue_separate(self):
        rows = []
        for seed in study.SEEDS:
            for arm in ("intact", *analysis.reference.COMPARISONS):
                rows.append({"seed": seed, "mode": "frozen" if arm == "frozen" else "gated",
                             "arm": arm, "panel": "twin", "success": 8 if arm == "intact" else 0,
                             "witness": 8 if arm == "intact" else 0})
            rows.extend([{"seed": seed, "mode": "direct", "arm": "intact", "panel": "twin", "witness": 4},
                         {"seed": seed, "mode": "gated", "arm": "intact", "panel": "repeat", "witness": 1}])
        _, report = analysis.gates(rows)
        self.assertTrue(report["passed"])
        self.assertFalse(report["original_passed"])
        for r in rows:
            if r["mode"] == "direct" and r["seed"] in (95412, 95415):
                r["witness"] = 5
        _, report = analysis.gates(rows)
        self.assertFalse(report["passed"])
        self.assertEqual(report["positive_starts"], 4)

    def test_unchanged_forecast_and_acquisition_required(self):
        direct = {"outputs": {"before": {"op": "probe", **{k: [] for k in analysis.UPSTREAM}},
                               "acquire-1": {"op": "experience", "changes": 1}}}
        altered = {"outputs": {**direct["outputs"], "acquire-1": {"op": "experience", "changes": 0}}}
        with self.assertRaises(ValueError):
            analysis.compare_upstream({"direct": direct, "gated": altered, "frozen": altered})
        changed = {"outputs": {**direct["outputs"],
                               "before": {**direct["outputs"]["before"], "forecast": [[[130, 3]]]}}}
        with self.assertRaises(ValueError):
            analysis.compare_upstream({"direct": direct, "gated": changed, "frozen": changed})
