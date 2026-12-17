"""Small non-actuating regression and failure tests against the recorded laps."""

import unittest
from copy import deepcopy

from neural_scaling import runner

from . import live, verify


class Choice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(live.ARCHIVE)
        cls.original = runner.load(live.display.ARCHIVE)

    def setUp(self):
        self.active = deepcopy(self.bundle["sessions"][0])
        self.first = self.active["rows"][live.WARM]

    def reject(self):
        with self.assertRaises(ValueError):
            verify.compare(self.active, self.original)

    def test_all_steps_and_exposure(self):
        tables, result = verify.evaluate(self.bundle)
        self.assertEqual((result["free"], result["exposure"], result["native_proposals"]), (96, 96, 64))
        self.assertEqual(len(tables["sessions.csv"]), 6)
        with self.assertRaises(ValueError):
            live.fixed_key(95601, 17)

    def test_unapproved_output_stops_before_device(self):
        with self.assertRaises(ValueError):
            live.execute(None, None, None, "escape", None)
        self.first["proposal"]["action"] = 2
        self.reject()

    def test_key_receipt_and_release_required(self):
        self.first["event"]["hardware"] = 0
        self.reject()
        self.first["event"]["hardware"] = live.display.KEYS[self.first["key"]]
        self.first["reports"].pop()
        self.reject()

    def test_unacknowledged_reset(self):
        self.first["before"] = self.original["inputs"][0]["rgb"]
        self.reject()

    def test_wait_must_be_quiet(self):
        ordered = [r["rgb"] for r in self.original["inputs"]]
        live.check_surface(ordered[1], "wait", [], None, ordered[1], ordered)
        with self.assertRaises(ValueError):
            live.check_surface(ordered[1], "wait", [], None, ordered[2], ordered)

    def test_proposal_inherits_real_predecessor(self):
        self.first["proposal"]["trace_copy"].clear()
        self.reject()

    def test_feedback_requires_correct_motor_copy(self):
        self.first["receipt"]["copy"].clear()
        self.reject()

    def test_changed_sensor_impulse(self):
        self.first["pulse"][0][0] += 1
        self.reject()

    def test_frozen_cannot_change(self):
        self.active = deepcopy(self.bundle["sessions"][1])
        self.active["rows"][-1]["receipt"]["changes"] = 1
        self.reject()


if __name__ == "__main__":
    unittest.main()
