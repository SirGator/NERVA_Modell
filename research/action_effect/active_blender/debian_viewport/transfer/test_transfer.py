"""Reject plausible discrepancies in otherwise complete signed archives."""

from copy import deepcopy
from unittest import TestCase

from neural_scaling import runner

from . import analyze, export


class Transfer(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(export.ARCHIVE)

    def test_bad_device_and_modal_receipts(self):
        for key, value in (("reports", [["left"]]), ("event", {"event": "RIGHT_ARROW", "pose": -1}),
                           ("after_pose", -2), ("before", "0" * 64)):
            with self.subTest(key=key):
                sessions = deepcopy(self.bundle["sessions"])
                sessions[0]["rows"][1][key] = value
                with self.assertRaises(ValueError):
                    export.receipts(sessions)

    def test_wait_cannot_hide_a_key(self):
        sessions = deepcopy(self.bundle["sessions"])
        sessions[1]["rows"][0]["reports"] = [["left"], []]
        with self.assertRaises(ValueError):
            export.receipts(sessions)

    def test_readonly_and_completeness(self):
        sessions = deepcopy(self.bundle["sessions"])
        sessions[1]["readonly"][0] = False
        with self.assertRaises(ValueError):
            export.receipts(sessions)
        with self.assertRaises(ValueError):
            export.receipts(sessions[:-1])

    def test_guard_pulse_addresses_and_unique_pairs(self):
        with self.assertRaises(ValueError):
            analyze.check_pulses([[1000, 384]], 64)
        with self.assertRaises(ValueError):
            analyze.step_rows(self.bundle | {"phasic": self.bundle["phasic"] * 2})

    def test_disconnected_latch(self):
        trial = self.bundle["trials"]["intact"][0]
        row = self.bundle["sessions"][0]["rows"][0]
        fine = self.bundle["stimuli"]
        with self.assertRaises(ValueError):
            analyze.motion.events(trial | {"after": []}, fine[row["before"]], fine[row["after"]])
