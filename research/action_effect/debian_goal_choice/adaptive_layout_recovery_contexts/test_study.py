"""Regression checks for the independent context and layout switches."""

import copy
import unittest
from unittest.mock import patch

from neural_scaling import runner

from . import study, verify


class ContextPreparation(unittest.TestCase):
    def test_fill_uses_the_physical_key_for_the_selected_character(self):
        room = verify.study.live.room
        guest, frames = object(), object()
        receipt = {"hid": "b", "key": "a", "hardware": room.lab.QCODE["b"]}
        with (patch.object(room.lab, "key", return_value=receipt) as send,
              patch.object(room.capture, "stable", return_value=b"frame"),
              patch.object(room.capture.Image, "save", return_value="image"),
              patch.object(room.corpus, "setup") as refresh):
            image, receipts = room.fill(guest, frames, "pattern", "a", False, True, physical_key="b")
        self.assertEqual(image, "image")
        self.assertEqual(receipts, [receipt] * 48)
        self.assertEqual(send.call_count, 48)
        send.assert_called_with(guest, "b")
        refresh.assert_not_called()


class ContextRecoveryAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(verify.RESULTS / "observations.json.gz")
        cls.summary = runner.load(verify.RESULTS / "summary.json")

    def test_summary_reproduces_published_counts(self):
        actual = verify.audit(self.bundle)
        self.assertEqual(actual, self.summary)
        self.assertEqual(len(actual["aggregate"]), 6)
        for data in self.bundle["sessions"]:
            self.assertEqual(len(data["records"]), 144)

    def test_rejects_relabelled_setup_in_swapped_context(self):
        bundle = copy.deepcopy(self.bundle)
        row = bundle["sessions"][0]["contexts"][4]["setup"][0]
        self.assertNotEqual(row["hid"], row["key"])
        row["hid"] = row["key"]
        with self.assertRaisesRegex(ValueError, "wrong setup receipts"):
            verify.audit(bundle)

    def test_rejects_reused_context_features_after_visual_switch(self):
        bundle = copy.deepcopy(self.bundle)
        contexts = bundle["sessions"][0]["contexts"]
        self.assertNotEqual(contexts[1]["tonic"], contexts[0]["tonic"])
        contexts[1]["tonic"] = contexts[0]["tonic"]
        with self.assertRaisesRegex(ValueError, "wrong sensor context"):
            verify.audit(bundle)
