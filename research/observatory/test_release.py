"""A withheld motor candidate must not enter the executed action history."""
from pathlib import Path
from unittest.mock import patch
import unittest

from . import live


class ReleaseTests(unittest.TestCase):
    def test_external_clock_preserves_the_raw_decision(self):
        for key in ([], ["a"], ["d"]):
            output = {"keys": key.copy()}
            for i in range(24):
                sent = live.transmitted("tap", ["a", "d"], output, i, 8)
                self.assertEqual(sent, key if i in (7, 15, 23) else [])
                self.assertEqual(live.transmitted("tap", None, output, i, 1), key)
                self.assertEqual(output["keys"], key)
        for mode, i, period in (("tap", 1, 0), ("tap", -1, 1),
                                ("held", 0, 3), ("tap", 0, True)):
            with self.assertRaises(ValueError):
                live.transmitted(mode, None, {"keys": ["d"]}, i, period)

    def test_reconstruct_real_feedback_even_if_last_candidate_was_withheld(self):
        meta = dict(parent=None, observations=3, act_every=2, mode="tap",
                    binary="test", config={})
        samples = [(dict(i=i, sent=sent), dict(keys=["d"], structure=None))
                   for i, sent in enumerate([[], ["d"], []])]
        with patch.object(live.journal, "validated", return_value=meta), \
                patch.object(live.journal, "fingerprint", return_value="test"), \
                patch.object(live.journal, "replay", return_value=samples):
            self.assertEqual(live.restore_model(Path("."), None, {}, {}), [])
            samples[0][0]["sent"] = ["d"]
            with self.assertRaisesRegex(ValueError, "recorded device"):
                live.restore_model(Path("."), None, {}, {})
