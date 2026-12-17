"""Small edge cases and deliberate corruptions of in-memory packet records."""

from unittest import TestCase

from .metrics import check_packets, measure
from .study import HERE, runner


class Metrics(TestCase):
    def test_isolation_requires_first_and_strict_gap(self):
        for times, yes in [([], 0), ([12], 1), ([12, 12], 0), ([12, 402], 0), ([12, 403], 1)]:
            reply = {"quorum_us": times, "action": "wait" if not times else "a"}
            trial = measure("test", {"reply": reply, "packets": []}, "a")
            self.assertEqual(trial["isolated"], yes)
            self.assertEqual(trial["near"] + trial["no_quorum"] + trial["isolated"], 1)

    def test_wrong_packet_amplitude_rejected(self):
        source = runner.load(HERE / "results/pilot/observations.json.gz")["records"][0]
        trial = source["probes"][0]
        check_packets(trial, 1, source["delays"])
        positive = next(p for p in trial["arms"]["both"]["packets"] if p[4] > 0)
        positive[4] *= 2
        with self.assertRaisesRegex(ValueError, "dose or delay"):
            check_packets(trial, 1, source["delays"])
