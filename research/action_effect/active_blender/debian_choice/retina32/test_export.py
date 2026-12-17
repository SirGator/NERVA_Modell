"""Public checks of pairing, direction, the model boundary and the archived evidence."""

from copy import deepcopy
import unittest

from neural_scaling import runner

from . import export, motion


class Retrospective(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        samples, labels = export.verify_export()
        cls.samples, cls.labels = samples["rows"], labels["rows"]
        cls.native = runner.load(motion.ARCHIVE)["native"]

    def test_only_real_unprompted_steps(self):
        for seed in export.live.SEEDS:
            for arm in export.live.ARMS:
                actual = [r["step"] for r in self.samples if (r["seed"], r["arm"]) == (seed, arm)]
                self.assertEqual(actual, list(range(17, 33)))

    def test_boundary_keys_have_no_direction(self):
        blocked = [r for r in self.labels if r["blocked"]]
        self.assertEqual(len(blocked), 46)
        for r in blocked:
            self.assertEqual(r["retinal_direction"], 0)
            self.assertIn(r["hardware"], (113, 114))
            self.assertEqual(r["before_sha256"], r["after_sha256"])

    def test_reversal_does_not_send_metadata(self):
        payload = motion.request("reversed", self.samples)
        self.assertEqual(set(payload), {"pairs", "mode"})
        for pair, row in zip(payload["pairs"], self.samples, strict=True):
            self.assertEqual(pair, {"before": row["after"], "after": row["before"]})

    def test_tenth_is_inclusive(self):
        self.assertEqual(motion.direction([(1, 0, 0, 1)] * 11 + [(2, 0, 0, -1)] * 9), 1)
        self.assertEqual(motion.direction([(1, 0, 0, 1)] * 11 + [(2, 0, 0, -1)] * 10), 0)

    def test_lost_latch_is_rejected(self):
        first = self.samples[0]
        trial = deepcopy(self.native["intact"]["trials"][motion.identity(first)])
        trial["before"].pop()
        with self.assertRaises(ValueError):
            motion.events(trial, first["before"], first["after"])


if __name__ == "__main__":
    unittest.main()
