"""Regression tests for the paired live recovery transcript."""

import copy
import unittest

from neural_scaling import runner

from . import verify


class RecoveryAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(verify.RESULTS / "observations.json.gz")
        cls.summary = runner.load(verify.RESULTS / "summary.json")

    def test_summary_reproduces_published_counts(self):
        actual = verify.audit(self.bundle)
        self.assertEqual(actual, self.summary)
        for phase in actual["aggregate"]:
            for arm in phase.values():
                self.assertLessEqual(arm["autonomous_visible"], arm["visible"])
                self.assertLessEqual(arm["visible"] - arm["autonomous_visible"], arm["interventions"])

    def test_rejects_an_unjustified_recovery_action(self):
        bundle = copy.deepcopy(self.bundle)
        row = next(row for row in bundle["sessions"][0]["records"]
                   if row["arm"] == "recovery" and row["phase"] == row["index"] == 1)
        row["outcome"]["action"] = "b" if row["proposal"]["action"] == "a" else "a"
        with self.assertRaisesRegex(ValueError, "physical HID report differs"):
            verify.audit(bundle)
