"""Small safeguards for physical pairing, failure accounting and threshold changes."""

import unittest
from csv import DictReader

from neural_scaling import runner

from . import analysis, capture


class Tests(unittest.TestCase):
    def test_bad_ack_or_missing_release(self):
        tap = {"event": {"key": "ret", "hardware": 36}, "action": "ret", "reports": [["ret"], []]}
        self.assertEqual(capture.deliver(tap), 2)
        for bad in ({"action": "wait"}, {"reports": [["ret"]]}, {"event": {"key": "ret", "hardware": 9}}):
            with self.assertRaises(ValueError):
                capture.deliver(tap | bad)
        self.assertIsNone(capture.deliver({"event": {}, "action": "wait", "reports": []}))

    def test_calibration_rejects_replaced_pulses(self):
        data = runner.load(capture.PILOT)
        analysis.calibration(data)
        next(r for r in data["sessions"][0]["records"] if r["kind"] == "decision")["tonic"] = []
        with self.assertRaises(ValueError):
            analysis.calibration(data)

    def test_aborted_lap_keeps_denominators(self):
        with capture.policy.STATE_TABLE.open() as file:
            states = {row["screen"]: row["state"].split("/") for row in DictReader(file)}
        session = {"seed": capture.SEEDS[0], "records": [{"kind": "failure", "reason": "TimeoutError"}]}
        rows, runs, report = analysis.audit(session, capture.policy.load_fixture(), states)
        self.assertFalse(report["complete"])
        self.assertEqual(len(rows), 256)
        self.assertEqual([r["n"] for r in runs], [64] * 4)
        self.assertEqual(sum(r["valid"] for r in runs), 0)

    def test_gate_requires_diversity_and_documents(self):
        reports = [{"complete": True, "errors": 0} for _ in capture.SEEDS]
        runs = [{"mode": m, "seed": s, "n": 64, "valid": 64, "unique": 10 + 2 * int(m == "local"),
                 "waits": 2, "visible": 42 + int(m == "local"), "documents": 3}
                for s in capture.SEEDS for m in capture.policy.MODES]
        self.assertTrue(analysis.decision(runs, reports)[1]["exploration"])
        runs[0]["documents"] -= 1
        self.assertFalse(analysis.decision(runs, reports)[1]["exploration"])
        runs[0]["documents"] += 1
        for row in runs:
            row["unique"] = 10
        self.assertFalse(analysis.decision(runs, reports)[1]["exploration"])
