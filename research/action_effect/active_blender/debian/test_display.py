"""Public checks independent of a running VM, renderer or access to the private images."""

import unittest
from copy import deepcopy

from neural_scaling import runner

from . import capture, verify


class Display(unittest.TestCase):
    def setUp(self):
        self.bundle = runner.load(capture.ARCHIVE)

    def test_receipt_must_be_acknowledged_and_released(self):
        for field, value in (("event", {"hardware": 114, "key": "left"}), ("reports", [["left"]])):
            broken = deepcopy(self.bundle)
            broken["receipts"][1][field] = value
            with self.assertRaises(ValueError):
                verify.compare(broken)

    def test_wrong_boundary_is_rejected(self):
        rows = self.bundle["receipts"]
        self.assertEqual(rows[3]["before"], rows[3]["after"])
        rows[3]["after"] = rows[0]["before"]
        with self.assertRaises(ValueError):
            verify.compare(self.bundle)

    def test_reversal_requires_times_and_signs(self):
        _, old = verify.compare(self.bundle)
        moving = next(row for row in self.bundle["effects"] if row["pixels"])
        moving["pulse"][0][0] += 1
        _, changed = verify.compare(self.bundle)
        self.assertEqual(old["reversed"], changed["reversed"] + 1)

    def test_launcher_adds_just_local_read_only_assets(self):
        script = capture.boot_script()
        self.assertIn("install -m 0444", script)
        self.assertIn("-nic none", script)
        self.assertNotIn("-drive", script)
        self.assertNotIn("-netdev", script)
        self.assertIn('-cdrom "$iso"', script)
