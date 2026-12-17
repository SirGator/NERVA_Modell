"""Finite text examples and safeguards for live physical continuity."""

import unittest
from itertools import product
from unittest.mock import patch

from . import analysis, capture


class FlowTests(unittest.TestCase):
    def test_shift_and_full_ceiling(self):
        for start in "ab":
            state = start * 48
            self.assertEqual(analysis.advance(state, start), state)
            self.assertEqual(analysis.advance(state, "wait"), state)
            for key in capture.control(94071, start, "alternating"):
                next_state = analysis.advance(state, key)
                self.assertNotEqual(next_state, state)
                state = next_state
        for word in product("ab", repeat=5):
            state = "a" * 43 + "".join(word)
            for key in "ab":
                self.assertEqual(analysis.advance(state, key) == state, state == key * 48)

    def test_idle_control_and_invalid_hardware_or_image(self):
        row = dict(action="idle", before="u", after="u", old=[], pulse=[], pixels=0,
                   event=None, reports=[], elapsed_us=100000)
        self.assertTrue(analysis.physical(row, "idle", "u", "a" * 48))
        tap = row | dict(action="b", after="v", event=analysis.checks.hid("b"),
                         reports=[["b"], []], pixels=374, pulse=[[1270, 3]])
        self.assertTrue(analysis.physical(tap, "b", "u", "a" * 48))
        self.assertFalse(analysis.physical(tap, "b", "w", "a" * 48))
        self.assertFalse(analysis.physical(tap | dict(event={}), "b", "u", "a" * 48))
        self.assertFalse(analysis.physical(tap, "b", "u", "b" * 48))

    def test_no_training_leak_to_control(self):
        for seed in capture.SEEDS:
            self.assertCountEqual(capture.schedule(seed), product("ab", capture.ARMS))
            self.assertEqual(capture.control(seed, "a", "random_ab"),
                             capture.control(seed, "b", "random_ab"))
            self.assertEqual(len(list(capture.training(seed))), 36)
        with patch.object(capture.live, "stream", return_value={}) as stream:
            capture.feedback(None, {"event": {"hid": "a"}, "pulse": [[1010, 2]],
                                    "before": "not for model", "letters": "not for model"})
            stream.assert_called_once_with(None, "feedback", motor="a", pulses=[[1010, 2]])

    def test_aborted_guest_retains_every_denominator(self):
        rows, summary = analysis.audit({"seed": 94071, "records": [
            {"kind": "failure", "reason": "TimeoutError"}]})
        self.assertFalse(summary["complete"])
        self.assertEqual(len(rows), 768)
        self.assertTrue(all(r["outcome"] == "invalid" for r in rows))

    def test_each_context_and_random_limit(self):
        reports = [{"complete": True, "errors": 0} for _ in capture.SEEDS]
        paths = [{"seed": s, "letter": c, "arm": m, "useful": k}
                 for s in capture.SEEDS for c in "ab"
                 for m, k in (("trained", 63), ("trained_frozen", 62),
                              ("random_ab", 64), ("alternating", 64))]
        self.assertTrue(analysis.gate(paths, reports)["passed"])
        paths[0]["useful"] = 62
        self.assertFalse(analysis.gate(paths, reports)["passed"])
        paths[0]["useful"] = 63
        paths[3]["useful"] = 63
        self.assertFalse(analysis.gate(paths, reports)["passed"])
