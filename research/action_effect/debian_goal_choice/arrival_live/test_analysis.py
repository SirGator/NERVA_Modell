"""Public verification of hardware, exposure and denominator invariants."""

import unittest
from copy import deepcopy

from neural_scaling import runner

from . import analysis, capture


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = runner.load(capture.ARCHIVE)
        cls.cues, cls.images = capture.physical.load_views()

    def audit(self, session):
        return analysis.audit(session, capture.CASES[0], self.cues, self.images)

    def test_denominators_on_abort(self):
        session = deepcopy(self.data["sessions"][0])
        session["records"] = [session["records"][0], {"kind": "failure", "reason": "test"}]
        rows, _, _, status = self.audit(session)
        self.assertEqual(len(rows), 45)
        self.assertEqual(sum(r["correct"] for r in rows), 0)
        self.assertEqual(status["complete"], 0)

    def test_switched_hardware_cannot_follow_symbol(self):
        session = deepcopy(self.data["sessions"][0])
        example = next(r for r in session["records"]
                       if r["kind"] == "training" and r["block"] == 73 and r["action"] == "a")
        self.assertEqual(example["event"], {"hid": "a", "hardware": 38, "key": "b"})
        example["reports"] = [["b"], []]
        self.assertEqual(self.audit(session)[-1]["errors"], 1)

    def test_effect_determined_by_whole_image(self):
        session = deepcopy(self.data["sessions"][0])
        example = next(r for r in session["records"]
                       if r["kind"] == "trial" and r["block"] == 96
                       and r["mode"] == "confirmed" and r["goal"] == "a")
        example["after"] = example["before"]
        rows, _, _, status = self.audit(session)
        self.assertEqual(status["errors"], 1)
        self.assertTrue(any(r["mode"] == "confirmed" and r["block"] == 96 and
                            r["goal"] == "a" and r["correct"] == 0 for r in rows))

    def test_receipt_identity_and_trace(self):
        session = deepcopy(self.data["sessions"][0])
        row = next(r for r in session["records"] if r["kind"] == "training" and r["action"] == "a")
        row["traces"]["confirmed"]["motors"] = []
        with self.assertRaises((AssertionError, ValueError, RuntimeError)):
            self.audit(session)
