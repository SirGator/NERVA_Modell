"""Cross-run mix-ups should fail even in a checkout without guest media."""

from pathlib import Path
from unittest import TestCase

from .line_history import read
from .line_series import output_gaps, verify

LATER = Path(__file__).with_name("line-04.json.gz")


class ContinuationTests(TestCase):
    def test_gap_runs_stop_at_rest_and_guest_returns(self):
        def row(i, phase=0, spikes=0, keys=(), sent=()):
            return {
                "i": i,
                "phase": phase,
                "sent": sent,
                "keys": keys,
                "regions": [[0]] * 9 + [[spikes]],
                "motor": [spikes],
            }

        rows = [
            row(0),
            row(1, spikes=1),
            row(2, phase=2),
            row(3, phase=3, spikes=2, keys=["alt"]),
            row(4, phase=3),
            row(5, phase=3, spikes=2, keys=["a"], sent=["a"]),
        ]
        self.assertEqual(
            output_gaps(rows, {4}),
            {
                "causes": {"no_spikes": 2, "filtered": 1, "no_decoded_key": 1},
                "runs": [(1, 2), (2, 1)],
            },
        )

    def test_recovery_must_match_the_probe(self):
        data = read(LATER)
        control = data["extension"][0]["light_controls"][0]
        control["after"][0][0] = not control["after"][0][0]
        with self.assertRaisesRegex(ValueError, "inconsistent recovery"):
            verify(data)

    def test_published_continuation(self):
        self.assertEqual(verify(read(LATER)), 38853)

    def test_different_sources_and_clock_rejected(self):
        for field in (
            "from_window",
            "model_sha256",
            "journal_sha256",
            "probes",
            "synapses_at_start",
        ):
            with self.subTest(field=field):
                data = read(LATER)
                data["extension"][0]["history"][field] = None
                with self.assertRaises(ValueError):
                    verify(data)

    def test_missing_group_and_changed_response_rejected(self):
        for missing in (True, False):
            with self.subTest(missing=missing):
                data = read(LATER)
                arms = data["extension"][0]["information"]["results"]["arms"]
                scores = arms["off"]["lag"][3]["scores"]
                if missing:
                    del scores["h2_pattern"]
                else:
                    scores["h2_pattern"]["correct"] += 1
                with self.assertRaises(ValueError):
                    verify(data)

    def test_hemisphere_balance_is_checked_separately(self):
        data = read(LATER)
        start = data["extension"][0]["pairs"]["hemispheres"]["start"]
        start[0][0] -= 1
        start[0][1] += 1
        with self.assertRaisesRegex(ValueError, "inventory changed"):
            verify(data)
