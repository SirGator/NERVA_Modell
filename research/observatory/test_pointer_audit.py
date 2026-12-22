import unittest

from .pointer_audit import target, winner


class PointerAuditTests(unittest.TestCase):
    def test_equal_counts_use_first_spike_and_abstain_on_exact_tie(self):
        pulses = {"kp_2": [20, 40], "kp_4": [18, 60], "kp_8": []}
        self.assertEqual(winner(pulses, pulses), "kp_4")
        pulses["kp_2"][0] = 18
        self.assertIsNone(winner(pulses, pulses))
        self.assertEqual(winner(pulses, pulses, {"kp_2": 1}), "kp_4")

    def test_direction_control_requires_a_spike_and_does_not_read_position(self):
        pulses = {"kp_2": [20, 40, 60], "kp_4": [25, 50], "kp_8": []}
        self.assertEqual(winner(pulses, pulses, {"kp_2": 24, "kp_4": 0}), "kp_4")
        self.assertIsNone(winner(pulses, ["kp_8"]))
        self.assertEqual(target((32767, 32767), "kp_2"), (32767, 32767))
        self.assertEqual(target((32767, 32767), "kp_4"), (31743, 32767))
