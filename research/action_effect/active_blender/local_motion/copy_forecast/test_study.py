"""Public integrity checks, including negative controls for observer leakage."""

from collections import Counter
from copy import deepcopy
import unittest

from neural_scaling import runner

from . import analyze, corpus, study


class Forecast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.first = runner.load(study.ARCHIVE)["sessions"][0]

    def test_exact_balance_without_effect_replacement(self):
        for seed in corpus.SEEDS:
            original = study.request(seed, "learned")
            for arm in study.ARMS:
                job = study.request(seed, arm)
                self.assertEqual(job["probes"], original["probes"])
                for current, measured in zip(job["training"], original["training"], strict=True):
                    self.assertEqual(set(current), {"before", "after", "motor"})
                    self.assertEqual(current["before"], measured["before"])
                    self.assertEqual(current["after"], measured["after"])
            mixed = study.request(seed, "mixed")
            counts = Counter((a["motor"], b["motor"]) for a, b in
                             zip(original["training"], mixed["training"], strict=True))
            self.assertEqual(counts, {(0, 0): 4, (0, 1): 4, (1, 0): 4, (1, 1): 4})

    def test_unsupported_early_spike_rejected(self):
        record = deepcopy(self.first)
        record["trace"]["training"][0]["early"] = [[4100, 1]]
        with self.assertRaises(ValueError):
            analyze.measure(record)

    def test_false_local_update_rejected(self):
        record = deepcopy(self.first)
        record["trace"]["training"][2]["changes"][0][3] = 0
        with self.assertRaises(ValueError):
            analyze.measure(record)

    def test_missing_late_observation_rejected(self):
        record = deepcopy(self.first)
        record["trace"]["training"][0]["late"] = []
        with self.assertRaises(ValueError):
            analyze.measure(record)

    def test_blocked_keys_are_not_neutral_waits(self):
        _, test = study.cohort(95601)
        blocked = [r for r in test if r["panel"] == "blocked"]
        waits = [r for r in test if r["panel"] == "wait"]
        self.assertEqual((len(blocked), len(waits)), (23, 16))
        self.assertTrue(all(r["truth"] == 0 and r["before"] == r["after"] for r in blocked + waits))
        self.assertTrue(all(r["motor"] in (0, 1) for r in blocked))
        self.assertTrue(all(r["motor"] is None for r in waits))


if __name__ == "__main__":
    unittest.main()
