"""Public failure and continuity checks, without launching or interacting with guests."""

from copy import deepcopy
import unittest

from neural_scaling import runner

from . import capture, verify


class Choice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(capture.ARCHIVE)
        cls.optical = runner.load(capture.RESULTS / "pixels.json")

    def setUp(self):
        self.lap = deepcopy(self.bundle["sessions"][0])
        self.measurements = deepcopy(self.optical[0])
        self.first = self.lap["rows"][capture.live.WARM]

    def reject(self):
        with self.assertRaises(ValueError):
            verify.compare(self.lap, self.measurements)

    def test_guest_requires_read_only_media_and_no_network(self):
        script = capture.viewport.boot_script()
        self.assertIn("readonly=on", script)
        self.assertIn("-nic none", script)
        self.assertIn('mount -t ext4 -o ro,noload,nodev,nosuid', script)

    def test_camera_action_requires_both_receipts(self):
        self.first["event"]["pose"] += 1
        self.reject()
        self.first["event"]["pose"] -= 1
        self.first["reports"].pop()
        self.reject()

    def test_wait_and_out_of_scope_key(self):
        capture.check_receipt(1, "wait", 1, [], None)
        with self.assertRaises(ValueError):
            capture.check_receipt(1, "wait", 1, [["right"], []], None)
        with self.assertRaises(ValueError):
            capture.execute(None, None, None, 0, "escape")

    def test_same_camera_at_edge_requires_acknowledgment(self):
        capture.check_receipt(-2, "left", -2, [["left"], []], {"event": "LEFT_ARROW", "pose": -2})
        with self.assertRaises(ValueError):
            capture.check_receipt(-2, "left", -2, [["left"], []], None)

    def test_one_channel_jitter_does_not_imply_motion(self):
        entry = {"step": 1, "before_pose": -2, "after_pose": -2, "before": "a", "after": "b",
                 "pixels": 1, "repeat_exact": False}
        optical = {"step": 1, "changed_pixels": 1, "max_channel_step": 1, "max_channel_from_first_view": 1,
                   "different_pixels_from_first_view": 1, "marker_dx_px": [0., 0.]}
        self.assertTrue(verify.check_movement(entry, optical))
        optical["marker_dx_px"] = [40., 20.]
        self.assertFalse(verify.check_movement(entry, optical))

    def test_continuous_history(self):
        self.first["before"] = "reset"
        self.reject()

    def test_no_external_action_replacement(self):
        self.first["proposal"]["action"] = 2
        self.reject()

    def test_frozen_cannot_change(self):
        self.lap = deepcopy(self.bundle["sessions"][1])
        self.measurements = deepcopy(self.optical[1])
        self.lap["rows"][0]["receipt"]["changes"] = 1
        self.reject()

    def test_identity_across_arm_and_technical_counts(self):
        _, gate = verify.evaluate(self.bundle, self.optical)
        self.assertEqual((gate["sessions"], gate["exposure"], gate["free"], gate["native_proposals"]),
                         (6, 96, 96, 64))


if __name__ == "__main__":
    unittest.main()
