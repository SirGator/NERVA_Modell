"""The fixed candidate must pass both comparisons, independent of other arms."""

from unittest import TestCase

from .study import HERE, PRIMARY, decision, runner, validate


class Dose(TestCase):
    def test_primary_cannot_be_substituted(self):
        rows = [
            {"arm": PRIMARY, "reference": "flat_1000", "isolated": .20, "wait": .10},
            {"arm": PRIMARY, "reference": "spread_1000", "isolated": .10,
             "wait": 0, "isolated_low": .001},
            {"arm": "spread_750", "reference": "spread_1000", "isolated": .50,
             "wait": 0, "isolated_low": .40},
        ]
        self.assertTrue(decision(rows)["passed"])
        rows[1]["isolated_low"] = 0
        self.assertFalse(decision(rows)["passed"])
        rows[1]["isolated_low"] = .001
        rows[0]["wait"] = .11
        self.assertFalse(decision(rows)["passed"])

    def test_packet_shift_detected(self):
        first = runner.load(HERE / "results/observations.json.gz")["records"][0]
        trial = first["probes"][0]
        delays = dict(first["delays"])
        validate(trial, 1, delays)
        packets = trial["arms"][PRIMARY]["packets"]
        next(p for p in packets if p[4] > 0)[0] += 1
        with self.assertRaisesRegex(ValueError, "dispersion"):
            validate(trial, 1, delays)
