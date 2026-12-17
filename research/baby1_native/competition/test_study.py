"""Small boundary checks for the external motor diagnostics."""

from unittest import TestCase

from .study import can_arrive, stats


class Timing(TestCase):
    def test_arrival_must_target_another_group(self):
        self.assertFalse(can_arrive([40, 50], [None, 20], 20, 50))
        self.assertTrue(can_arrive([40, 50], [30, None], 20, 50))
        self.assertFalse(can_arrive([40, 50], [30, None], 20, 50, strict=True))
        self.assertTrue(can_arrive([50, 50], [29, None], 20, 50, strict=True))

    def test_inclusive_window_keeps_silence_and_ties(self):
        steps = [
            ["wait", [None, None], [], [None, None]],
            ["wait", [100, 100], [], [None, None]],
            ["left", [100, 490], [], [None, None]],
            ["left", [100, 491], [], [None, None]],
        ]
        row = stats({"steps": steps, "fork": [steps[0], steps[2]]}, 180)
        self.assertEqual(row["near_quorum"], 0.5)
        self.assertEqual(row["wait"], 0.5)
        self.assertEqual(row["output_types"], 1)
        self.assertTrue(row["changed_fork"])
