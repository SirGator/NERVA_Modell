"""Audit local predictions, signs and provenance of recorded interventions."""

from unittest import TestCase
from unittest.mock import patch

from . import intrinsic_contribution as experiment


class ContributionTests(TestCase):
    def test_exact_first_spike_matches_and_negative_control(self):
        data = experiment.read(experiment.RESULT)
        experiment.verify(data)
        rows = [r for run in data["runs"].values() for r in run["rows"]]
        self.assertEqual(len(rows), 768)
        for expected, scope in ((140, rows), (633, [r["frame"] for r in rows])):
            estimate = experiment.tally(scope, "passive")
            self.assertEqual(
                estimate,
                {
                    "neither": len(rows) - expected,
                    "observed": expected,
                    "predicted": expected,
                    "exact": expected,
                },
            )
        frame_rows = [r["frame"] for r in rows]
        self.assertEqual(experiment.tally(frame_rows, "instant")["exact"], 65)

    def test_rejects_reversing_the_measured_polarity(self):
        data = experiment.read(experiment.RESULT)
        row = next(r for r in data["runs"]["33025-E"]["rows"] if r["passive"])
        t, n, sign = row["passive"]
        with (
            patch.dict(row["frame"], passive=[t, n, -sign]),
            patch.dict(row, passive=[t, n, -sign]),
            self.assertRaisesRegex(ValueError, "invalid prediction"),
        ):
            experiment.verify(data)
