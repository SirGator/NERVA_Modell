"""Small counterexamples to scoring unverified actions or counting controls as successes."""

import unittest
from unittest.mock import patch

from . import analysis, capture, room


class LiveTests(unittest.TestCase):
    def test_receipt_and_physical_effect(self):
        ref = room.reference()["pattern", "a", "b"]
        row = dict(action="b", event=analysis.hid("b"), reports=[["b"], []],
                   elapsed_us=111111, before=ref["before"], after=ref["after"],
                   restored=ref["before"], refill=analysis.hid("a"), pixels=374,
                   pulse=ref["feedback"], old=[])
        self.assertTrue(analysis.physical(row, "b", "a", ref))
        for bad in (dict(event=analysis.hid("a")), dict(reports=[]), dict(pulse=[]),
                    dict(restored=ref["after"]), dict(after=ref["before"]), dict(refill=None)):
            self.assertFalse(analysis.physical(row | bad, "b", "a", ref))
        self.assertEqual(analysis.verdict("wait", False, True), "wait")
        self.assertEqual(analysis.verdict("a", False, True), "ineffective")
        self.assertEqual(analysis.verdict("a", True, False), "invalid")

    def test_planned_denominators_on_abort(self):
        aborted = [{"kind": "failure", "reason": "TimeoutError"}]
        requests, reports = [], []
        for seed in capture.SEEDS:
            trials, report = analysis.audit({"seed": seed, "records": aborted}, room.reference())
            requests += [r for r in trials if r["arm"] in capture.ALL and r["slot"] <= 48]
            reports.append(report)
        self.assertEqual(len(requests), 864)
        self.assertTrue(all(r["outcome"] == "invalid" for r in requests))
        gate = analysis.decision(requests, reports)
        self.assertFalse(gate["passed"])
        self.assertEqual([x["n"] for x in gate["contexts"].values()], [80, 64])

    def test_two_contexts_and_threshold(self):
        requests = []
        reports = [{"complete": True, "errors": 0} for _ in capture.SEEDS]
        for seed in capture.SEEDS:
            for phase, _, context, slots in list(capture.sections(seed))[:3]:
                for index, slot in enumerate(slots):
                    for mode in ("local", "frozen", "random"):
                        ok = index < 8 + int(mode == "local")
                        requests.append(analysis.trial(seed, slot, phase, "pattern", context, mode, {},
                                                       "a", "useful" if ok else "ineffective"))
        self.assertTrue(analysis.decision(requests, reports)["passed"])
        for c in "ab":
            row = next(r for r in requests if r["arm"] == "local" and r["context"] == c)
            row["outcome"] = "ineffective"
            self.assertFalse(analysis.decision(requests, reports)["passed"])
            row["outcome"] = "useful"

    def test_yoked_ack_is_compared_to_physical_output(self):
        feedback = dict(op="feedback", motor="b", opportunity=4,
                        motor_copy=[[65000, 1]], native_effects=[], observations=[], effect_packets=0)
        record = {"event": analysis.hid("b"), "pulse": []}
        analysis.check_receipt(feedback, "yoked_frozen", 4, record)
        with self.assertRaises(ValueError):
            analysis.check_receipt(feedback, "yoked_copy_off", 4, record)
        with self.assertRaises(ValueError):
            analysis.check_receipt(feedback, "yoked_frozen", 4, record | {"event": analysis.hid("a")})

    def test_opportunity_partition(self):
        for seed in capture.SEEDS:
            schedule = tuple(analysis.planned(seed))
            self.assertEqual(len([s for s in schedule if s["kind"] == "control"]), 14)
            for slot in range(1, 53):
                physical = [s["arm"] for s in schedule
                            if s["kind"] == "attempt" and s["slot"] == slot]
                self.assertCountEqual(physical, capture.ALL if slot <= 48 else capture.MODES)
                self.assertFalse(any(arm in capture.YOKED for arm in physical))

    def test_yoked_observers_receive_ack_and_pulses_only(self):
        clients = {arm: object() for arm in capture.MODES + capture.YOKED}
        example = {"action": "a", "event": analysis.hid("b"),
                   "pulse": [[555, 3]], "after": "not for neural input"}
        with patch.object(capture, "stream", return_value={}) as stream:
            receipts = capture.commit(clients, "local", example)
            self.assertEqual(set(receipts), {"local", *capture.YOKED})
            for call in stream.call_args_list:
                self.assertEqual(call.args[1], "feedback")
                self.assertEqual(call.kwargs, {"motor": "b", "pulses": [[555, 3]]})
            self.assertEqual(capture.commit(clients, "random", example), {})
            self.assertEqual(stream.call_count, 5)
