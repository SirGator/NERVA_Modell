"""Regression tests for the physical layout audit."""

import copy
import unittest

from neural_scaling import runner

from . import study, verify


class LayoutAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bundle = runner.load(verify.RESULTS / "observations.json.gz")
        cls.refs = study.room.reference()

    def test_summary_reproduces_published_counts(self):
        actual = verify.audit(self.bundle)
        self.assertEqual(actual, runner.load(verify.RESULTS / "summary.json"))

    def test_rejects_relabelled_native_feedback(self):
        session = copy.deepcopy(self.bundle["sessions"][0])
        row = next(row for row in session["records"]
                   if row["phase"] == 2 and row["proposal"]["action"] != "wait")
        row["feedback"]["motor"] = row["outcome"]["event"]["key"]
        with self.assertRaisesRegex(ValueError, "wrong native feedback receipt"):
            verify.verify_session(session, self.refs)

    def test_rejects_changed_precondition_after_layout_switch(self):
        session = copy.deepcopy(self.bundle["sessions"][0])
        row = next(row for row in session["records"] if row["phase"] == 2)
        row["outcome"]["before"] = row["outcome"]["after"] + "0"
        with self.assertRaisesRegex(ValueError, "physical before differs"):
            verify.verify_session(session, self.refs)


if __name__ == "__main__":
    unittest.main()
